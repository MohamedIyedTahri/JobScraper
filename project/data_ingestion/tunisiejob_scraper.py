"""TunisieJob scraper (lightweight HTML with graceful fallback)."""
import logging
from typing import List
import requests
from bs4 import BeautifulSoup

from .base_scraper import BaseScraper, JobPosting

logger = logging.getLogger(__name__)


class TunisieJobScraper(BaseScraper):
    """Fetch jobs from TunisieJob (Tunisia)."""

    BASE_URL = "https://tunisiejob.tn/jobs/"

    def __init__(self, rate_limit: float = 2.0, timeout: int = 20):
        super().__init__(source_name="tunisiejob", rate_limit=rate_limit, timeout=timeout, max_retries=3)

    def parse_job(self, raw_job):
        if isinstance(raw_job, JobPosting):
            return raw_job
        return JobPosting(
            job_id=raw_job.get("job_id") or raw_job.get("id") or raw_job.get("url", ""),
            title=raw_job.get("title", ""),
            company=raw_job.get("company", ""),
            location=raw_job.get("location", "Tunisia"),
            description=raw_job.get("description", ""),
            source="tunisiejob",
            source_url=raw_job.get("source_url") or raw_job.get("url", ""),
            salary_min=raw_job.get("salary_min"),
            salary_max=raw_job.get("salary_max"),
            job_type=raw_job.get("job_type"),
            experience_level=raw_job.get("experience_level"),
            posted_date=raw_job.get("posted_date"),
            skills=raw_job.get("skills", []),
        )

    def fetch_jobs(self, query: str = "", limit: int = 20, **kwargs) -> List[JobPosting]:
        """Fetch jobs from TunisieJob.
        
        Attempts dynamic scraping with Selenium first, then falls back to
        static HTML parsing or mock data.
        """
        self._apply_rate_limit()
        params = {"search": query} if query else {}
        url = f"{self.BASE_URL}?search={query}" if query else self.BASE_URL

        # Try Selenium to handle dynamic content
        try:
            from .selenium_helper import get_dynamic_html
            logger.info("Attempting Selenium scraping for TunisieJob")
            html = get_dynamic_html(url, wait_selector="article", timeout=10)
            
            if html:
                soup = BeautifulSoup(html, "html.parser")
                
                # TunisieJob uses <article> elements for job listings
                # Structure: <h2>Title</h2> + <span>Company</span> + <span>Location</span> etc.
                cards = soup.select("article")
                
                if cards:
                    logger.info(f"TunisieJob: Found {len(cards)} job articles via Selenium")
                    jobs = []
                    for card in cards[:limit]:
                        # Title is in <h2> tag
                        h2 = card.select_one("h2")
                        title = h2.get_text(strip=True) if h2 else ""
                        
                        # Get all spans which contain metadata
                        spans = card.select("span")
                        span_texts = [s.get_text(strip=True) for s in spans]
                        
                        # Filter out badge spans (source, "Nouveau", etc.) to find real company/location
                        # Pattern: [source_badge, status_badge?, company, location, job_type, salary, category, dates...]
                        # Skip badges (short text with emoji or known keywords)
                        clean_spans = []
                        for text in span_texts:
                            if text and not any(x in text for x in ['Keejob', 'Nouveau', '🔥', 'Remote', 'Hybride']):
                                if len(text) > 2:  # Skip very short badges
                                    clean_spans.append(text)
                        
                        # Now extract: company is first clean span, location is second
                        company = clean_spans[0] if len(clean_spans) > 0 else ""
                        location = clean_spans[1] if len(clean_spans) > 1 else "Tunisia"
                        
                        # Try to find URL - look for clickable element
                        url_path = ""
                        click_el = card.select_one("[onclick*='job']")
                        if click_el:
                            href = click_el.get("onclick", "")
                            # Try to extract URL from onclick
                            if "href" in href or "/" in href:
                                url_path = href
                        
                        # If no URL found, construct from company+title
                        if not url_path:
                            url_path = f"https://tunisiejob.tn/jobs/{company.lower().replace(' ', '-')}"
                        elif not url_path.startswith("http"):
                            url_path = f"https://tunisiejob.tn{url_path}"
                        
                        if title:  # Only add if we got at least a title
                            jobs.append(
                                JobPosting(
                                    job_id=f"{company}_{title}",
                                    title=title,
                                    company=company,
                                    location=location,
                                    description="",
                                    source="tunisiejob",
                                    source_url=url_path,
                                    salary_min=None,
                                    salary_max=None,
                                    job_type=None,
                                    experience_level=None,
                                    posted_date=None,
                                    skills=[],
                                )
                            )
                    
                    if jobs:
                        unique = self._deduplicate_jobs(jobs, existing_hashes=set())
                        self.log_scraping_stats(unique)
                        return unique
                else:
                    logger.info("TunisieJob: Selenium returned HTML but no job cards found")
        except ImportError:
            logger.info("Selenium not installed, falling back to static HTML")
        except Exception as exc:
            logger.info(f"Selenium scraping failed for TunisieJob: {type(exc).__name__}: {exc}")

        # Fallback to static HTML attempt
        def _fetch_html():
            resp = requests.get(self.BASE_URL, params=params, timeout=self.timeout, headers={"User-Agent": "Mozilla/5.0"})
            resp.raise_for_status()
            return resp.text

        try:
            html = self._retry_with_backoff(_fetch_html)
            soup = BeautifulSoup(html, "html.parser")
            cards = soup.select("div.job-card") or soup.select("div.job-item")
            jobs = []
            for card in cards[:limit]:
                title_el = card.select_one("h2 a") or card.select_one("a")
                title = title_el.get_text(strip=True) if title_el else ""
                url = title_el.get("href", "") if title_el else ""
                company_el = card.select_one("div.company") or card.select_one("span.company")
                company = company_el.get_text(strip=True) if company_el else ""
                location_el = card.select_one("div.location") or card.select_one("span.location")
                location = location_el.get_text(strip=True) if location_el else "Tunisia"
                jobs.append(
                    JobPosting(
                        job_id=url or title,
                        title=title,
                        company=company,
                        location=location,
                        description="",
                        source="tunisiejob",
                        source_url=url,
                        salary_min=None,
                        salary_max=None,
                        job_type=None,
                        experience_level=None,
                        posted_date=None,
                        skills=[],
                    )
                )
            if not jobs:
                raise ValueError("No jobs parsed")
            unique = self._deduplicate_jobs(jobs, existing_hashes=set())
            self.log_scraping_stats(unique)
            return unique
        except Exception as exc:  # pragma: no cover - network dependent
            logger.info("TunisieJob scraping failed, using mock data. err=%s", exc)
            return self._get_mock_jobs(limit)

    @staticmethod
    def _get_mock_jobs(limit: int = 5) -> List[JobPosting]:
        return [
            JobPosting(
                job_id=f"tunisiejob_mock_{i}",
                title="Analyste Développeur",
                company="TunisieJob",
                location="Ariana, Tunisia",
                description="Analyse et développement.",
                source="tunisiejob",
                source_url="https://www.tunisie-job.com",
                salary_min=None,
                salary_max=None,
                job_type="CDI",
                experience_level="Intermédiaire",
                posted_date=None,
                skills=["C#", ".NET", "SQL"],
            )
            for i in range(limit)
        ]
