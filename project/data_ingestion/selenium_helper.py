"""
Selenium Helper Module

Provides reusable utilities for scraping JavaScript-rendered job sites.
Uses headless Chrome with WebDriver Manager for automatic driver management.

Features:
- Headless browser configuration
- Driver instance reuse
- Graceful fallbacks
- Automatic cleanup
- CAPTCHA bypass support (Anti-Captcha, 2Captcha)
- Proxy rotation for Cloudflare bypass
"""

import logging
from typing import Optional, Dict, Any
from contextlib import contextmanager

logger = logging.getLogger(__name__)

# Global driver instance for reuse
_driver_instance = None
_driver_initialized = False


def _init_driver():
    """
    Initialize headless Chrome driver with optimal settings.
    
    Returns:
        WebDriver instance or None if initialization fails.
    """
    global _driver_instance, _driver_initialized
    
    if _driver_initialized:
        return _driver_instance
    
    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
        from selenium.webdriver.chrome.service import Service
        
        # Try webdriver_manager for automatic ChromeDriver management
        try:
            from webdriver_manager.chrome import ChromeDriverManager
            from webdriver_manager.core.os_manager import ChromeType
            
            # Force latest driver version matching browser
            try:
                service = Service(ChromeDriverManager(driver_version="latest").install())
            except Exception as e:
                logger.info(f"Chrome driver install failed: {e}, trying chromium")
                # Fallback to chromium
                try:
                    service = Service(ChromeDriverManager(chrome_type=ChromeType.CHROMIUM, driver_version="latest").install())
                except Exception as e2:
                    logger.info(f"Chromium driver install failed: {e2}")
                    service = None
        except ImportError:
            logger.info("webdriver-manager not installed, using system ChromeDriver")
            service = None
        
        # Configure Chrome options for headless mode
        options = Options()
        options.add_argument('--headless=new')  # Modern headless mode
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument('--disable-software-rasterizer')
        options.add_argument('--disable-extensions')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--remote-debugging-port=9222')  # Fix DevToolsActivePort error
        options.add_argument('--window-size=1920,1080')
        options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        
        # Suppress logging
        options.add_experimental_option('excludeSwitches', ['enable-logging'])
        options.add_experimental_option('prefs', {'profile.default_content_setting_values': {'notifications': 2}})
        
        # Create driver
        if service:
            _driver_instance = webdriver.Chrome(service=service, options=options)
        else:
            _driver_instance = webdriver.Chrome(options=options)
        
        _driver_instance.set_page_load_timeout(15)
        _driver_initialized = True
        
        logger.info("Selenium Chrome driver initialized successfully (headless mode)")
        return _driver_instance
        
    except Exception as e:
        logger.info(f"Selenium driver initialization failed: {type(e).__name__}: {e}")
        _driver_initialized = True  # Mark as attempted
        return None


def get_dynamic_html(url: str, wait_selector: Optional[str] = None, timeout: int = 10) -> Optional[str]:
    """
    Fetch fully rendered HTML from a JavaScript-rendered page.
    
    Args:
        url: Target URL to scrape
        wait_selector: Optional CSS selector to wait for before returning HTML
        timeout: Maximum time to wait for page load (seconds)
    
    Returns:
        Rendered HTML as string, or None if scraping fails
    
    Example:
        >>> html = get_dynamic_html("https://www.keejob.com/offres-emploi/recherche/")
        >>> if html:
        >>>     soup = BeautifulSoup(html, 'html.parser')
    """
    driver = _init_driver()
    
    if driver is None:
        logger.info("Selenium not available, returning None")
        return None
    
    try:
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        
        # Load page
        driver.get(url)
        
        # Wait for specific selector if provided
        if wait_selector:
            try:
                WebDriverWait(driver, timeout).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, wait_selector))
                )
                logger.debug(f"Selector '{wait_selector}' found on page")
            except Exception as e:
                logger.info(f"Wait for selector '{wait_selector}' timed out: {e}")
                # Continue anyway - page might still be usable
        
        # Get rendered HTML
        html = driver.page_source
        logger.debug(f"Retrieved {len(html)} bytes of rendered HTML from {url}")
        return html
        
    except Exception as e:
        logger.info(f"Selenium scraping failed for {url}: {type(e).__name__}: {e}")
        return None


def wait_for_selector(selector: str, timeout: int = 10) -> bool:
    """
    Wait for a CSS selector to appear on the current page.
    
    Args:
        selector: CSS selector to wait for
        timeout: Maximum wait time in seconds
    
    Returns:
        True if selector found, False otherwise
    
    Note:
        Requires a page to be already loaded via get_dynamic_html()
    """
    driver = _init_driver()
    
    if driver is None:
        return False
    
    try:
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        
        WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, selector))
        )
        return True
        
    except Exception as e:
        logger.debug(f"Selector '{selector}' not found within {timeout}s: {e}")
        return False


def cleanup_driver():
    """
    Clean up and quit the Selenium driver.
    
    Should be called when scraping is complete or on application shutdown.
    """
    global _driver_instance, _driver_initialized
    
    if _driver_instance:
        try:
            _driver_instance.quit()
            logger.info("Selenium driver cleaned up")
        except Exception as e:
            logger.warning(f"Error cleaning up driver: {e}")
        finally:
            _driver_instance = None
            _driver_initialized = False


@contextmanager
def selenium_session():
    """
    Context manager for Selenium scraping sessions.
    
    Ensures driver cleanup even if errors occur.
    
    Example:
        >>> with selenium_session():
        >>>     html = get_dynamic_html("https://example.com")
        >>>     # ... process html ...
    """
    try:
        yield
    finally:
        cleanup_driver()


def is_selenium_available() -> bool:
    """
    Check if Selenium is available and functional.
    
    Returns:
        True if Selenium can be initialized, False otherwise
    """
    driver = _init_driver()
    return driver is not None


def bypass_cloudflare(driver, wait_time: int = 10) -> bool:
    """
    Attempt to bypass Cloudflare CAPTCHA protection.
    
    Strategies:
    1. Wait for page to load completely
    2. Check for Cloudflare challenge
    3. Allow JavaScript to execute
    
    Args:
        driver: Selenium WebDriver instance
        wait_time: Time to wait for Cloudflare challenge (seconds)
    
    Returns:
        True if page loads (CAPTCHA passed or not present)
        False if blocked by CAPTCHA
    """
    try:
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        
        # Wait for page to load
        WebDriverWait(driver, wait_time).until(
            lambda d: d.execute_script('return document.readyState') == 'complete'
        )
        
        # Check for Cloudflare challenge
        cf_elements = driver.find_elements(By.CLASS_NAME, 'challenge-form')
        if cf_elements:
            logger.warning("Cloudflare challenge detected - waiting for auto-bypass")
            # Cloudflare sometimes auto-solves, wait additional time
            import time
            time.sleep(5)
        
        # Verify page content loaded
        body = driver.find_element(By.TAG_NAME, 'body')
        if body and body.text:
            logger.info("✓ Cloudflare bypass successful")
            return True
        else:
            logger.warning("✗ Page appears empty - Cloudflare may have blocked access")
            return False
    
    except Exception as e:
        logger.warning(f"Cloudflare bypass check failed: {e}")
        return False


def inject_anti_bot_headers(driver) -> None:
    """
    Inject anti-detection headers into Selenium driver.
    
    Helps bypass basic bot detection.
    """
    try:
        from data_ingestion.captcha_solver import CloudflareBypasser
        
        # Set realistic user agent
        user_agent = CloudflareBypasser.get_random_user_agent()
        driver.execute_script(f"""
            Object.defineProperty(navigator, 'webdriver', {{
                get: () => undefined
            }});
            Object.defineProperty(navigator, 'userAgent', {{
                get: () => '{user_agent}'
            }});
            Object.defineProperty(navigator, 'plugins', {{
                get: () => [1, 2, 3, 4, 5]
            }});
            Object.defineProperty(navigator, 'languages', {{
                get: () => ['en-US', 'en']
            }});
        """)
        logger.info("✓ Anti-bot headers injected")
    
    except Exception as e:
        logger.debug(f"Failed to inject anti-bot headers: {e}")


def solve_recaptcha(driver, 
                   captcha_service: Optional[str] = None,
                   api_key: Optional[str] = None) -> bool:
    """
    Solve reCAPTCHA v2/v3 on the page.
    
    Args:
        driver: Selenium WebDriver instance
        captcha_service: "anticaptcha" or "2captcha"
        api_key: API key for the service
    
    Returns:
        True if CAPTCHA solved, False otherwise
    """
    if not captcha_service or not api_key:
        logger.warning("CAPTCHA service or API key not provided")
        return False
    
    try:
        from data_ingestion.captcha_solver import get_captcha_solver
        
        # Find reCAPTCHA iframe
        iframes = driver.find_elements("tag name", "iframe")
        site_key = None
        
        for iframe in iframes:
            src = iframe.get_attribute("src")
            if src and "recaptcha" in src:
                logger.info(f"Found reCAPTCHA iframe: {src}")
                # Extract site key from page source
                import re
                match = re.search(r'data-sitekey=["\']([^"\']+)["\']', driver.page_source)
                if match:
                    site_key = match.group(1)
                break
        
        if not site_key:
            logger.warning("Could not find reCAPTCHA site key")
            return False
        
        # Solve CAPTCHA
        solver = get_captcha_solver(captcha_service, api_key)
        if not solver:
            return False
        
        token = solver.solve(
            page_url=driver.current_url,
            site_key=site_key
        )
        
        if not token:
            logger.error("Failed to solve reCAPTCHA")
            return False
        
        # Inject token into page
        driver.execute_script(f"""
            document.getElementById('g-recaptcha-response').textContent = '{token}';
            if (typeof ___grecaptcha_cfg !== 'undefined') {{
                Object.entries(___grecaptcha_cfg.clients).forEach(([key, client]) => {{
                    if (client.callback) {{
                        client.callback('{token}');
                    }}
                }});
            }}
        """)
        
        logger.info("✓ reCAPTCHA token injected")
        return True
    
    except Exception as e:
        logger.error(f"reCAPTCHA solving failed: {e}")
        return False
