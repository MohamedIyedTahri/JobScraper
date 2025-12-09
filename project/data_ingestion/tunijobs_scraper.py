"""Tunijobs scraper (lightweight HTML with graceful fallback).

Note: Tunijobs uses Next.js with client-side rendering for job listings.
Static HTML scraping returns no jobs. Future enhancement could use
Selenium/Playwright for JS rendering, or integrate with Tunijobs API if available.
"""
import logging
from typing import List
import requests
from bs4 import BeautifulSoup

from .base_scraper import BaseScraper, JobPosting

logger = logging.getLogger(__name__)


class TunijobsScraper(BaseScraper):
    """Fetch jobs from Tunijobs (Tunisia).
    
    Current limitation: Site uses Next.js/JS rendering; scraper returns mock fallback.
    DOM selectors attempted:
    - div.job-card (not found)
    - div.job-list-item (not found)
    - Links with /job/ or /emploi/ (not found in static HTML)
    """

    BASE_URL = "https://www.tunijobs.com/"

    def __init__(self, rate_limit: float = 2.0, timeout: int = 20):
        super().__init__(source_name="tunijobs", rate_limit=rate_limit, timeout=timeout, max_retries=3)

    def parse_job(self, raw_job):
        if isinstance(raw_job, JobPosting):
            return raw_job
        return JobPosting(
            job_id=raw_job.get("job_id") or raw_job.get("id") or raw_job.get("url", ""),
            title=raw_job.get("title", ""),
            company=raw_job.get("company", ""),
            location=raw_job.get("location", "Tunisia"),
            description=raw_job.get("description", ""),
            source="tunijobs",
            source_url=raw_job.get("source_url") or raw_job.get("url", ""),
            salary_min=raw_job.get("salary_min"),
            salary_max=raw_job.get("salary_max"),
            job_type=raw_job.get("job_type"),
            experience_level=raw_job.get("experience_level"),
            posted_date=raw_job.get("posted_date"),
            skills=raw_job.get("skills", []),
        )

    def fetch_jobs(self, query: str = "", limit: int = 20, **kwargs) -> List[JobPosting]:
        """Fetch jobs from Tunijobs.
        
        Attempts dynamic scraping with Selenium first, then falls back to
        static HTML parsing or mock data.
        """
        self._apply_rate_limit()
        params = {"query": query} if query else {}
        url = f"{self.BASE_URL}?query={query}" if query else self.BASE_URL

        # Try Selenium for Next.js-rendered content
        try:
            from .selenium_helper import get_dynamic_html
            logger.info("Attempting Selenium scraping for Tunijobs")
            html = get_dynamic_html(url, wait_selector="a[href*='company/'][href*='/jobs/']", timeout=20)
            
            if html:
                soup = BeautifulSoup(html, "html.parser")
                # Each job card contains link: /company/<name>/jobs/<slug>
                links = soup.select("a[href*='company/'][href*='/jobs/']")
                if links:
                    logger.info(f"Tunijobs: Found {len(links)} job links via Selenium")
                    jobs = []
                    for link in links[:limit]:
                        # Card container is several parents up from the link
                        card = link
                        for _ in range(3):
                            if card.parent:
                                card = card.parent
                        title = link.get_text(strip=True)
                        url_path = link.get("href", "")
                        if url_path and not url_path.startswith("http"):
                            url_path = f"https://www.tunijobs.com{url_path}"
                        
                        # Company is in first <p>
                        company_el = card.select_one("p")
                        company = company_el.get_text(strip=True) if company_el else ""
                        
                        # Skills/tags in div.text-xs; posted date in spans
                        skills = [c.get_text(strip=True) for c in card.select("div.text-xs") if c.get_text(strip=True)]
                        spans = [s.get_text(strip=True) for s in card.select("span") if s.get_text(strip=True)]
                        posted_date = next((s for s in spans if "publié" in s.lower()), None)
                        location = "Tunisia"  # Not present on card
                        description = ""
                        job_type = None
                        
                        if title:
                            jobs.append(
                                JobPosting(
                                    job_id=url_path or title,
                                    title=title,
                                    company=company,
                                    location=location,
                                    description=description,
                                    source="tunijobs",
                                    source_url=url_path,
                                    salary_min=None,
                                    salary_max=None,
                                    job_type=job_type,
                                    experience_level=None,
                                    posted_date=posted_date,
                                    skills=skills,
                                )
                            )
                    if jobs:
                        unique = self._deduplicate_jobs(jobs, existing_hashes=set())
                        self.log_scraping_stats(unique)
                        return unique
                else:
                    logger.info("Tunijobs: Selenium returned HTML but no job links found")
        except ImportError:
            logger.info("Selenium not installed, falling back to static HTML")
        except Exception as exc:
            logger.info(f"Selenium scraping failed for Tunijobs: {type(exc).__name__}: {exc}")

        # Fallback to static HTML attempt
        def _fetch_html():
            resp = requests.get(
                self.BASE_URL, 
                params=params, 
                timeout=self.timeout, 
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
            )
            resp.raise_for_status()
            return resp.text

        try:
            html = self._retry_with_backoff(_fetch_html)
            soup = BeautifulSoup(html, "html.parser")
            
            # Try multiple selector patterns (as of Dec 2025, none work for Next.js-rendered content)
            cards = (
                soup.select("div.job-card") or 
                soup.select("div.job-list-item") or
                soup.select("article.job") or
                soup.select("li[class*='job']")
            )
            
            if not cards:
                logger.info("Tunijobs: no job cards found in static HTML (Next.js rendering required)")
                raise ValueError("No jobs parsed - JS rendering required")
            
            jobs = []
            for card in cards[:limit]:
                # DOM assumptions (if static HTML is ever added):
                # - Title in <h2><a> or <a> with job link
                # - Company in div/span.company
                # - Location in div/span.location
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
                        source="tunijobs",
                        source_url=url,
                        salary_min=None,
                        salary_max=None,
                        job_type=None,
                        experience_level=None,
                        posted_date=None,
                        skills=[],
                    )
                )
            
            unique = self._deduplicate_jobs(jobs, existing_hashes=set())
            self.log_scraping_stats(unique)
            return unique
            
        except Exception as exc:
            logger.info("Tunijobs scraping failed (expected for Next.js site), using mock data. err=%s", exc)
            return self._get_mock_jobs(limit)

    @staticmethod
    def _get_mock_jobs(limit: int = 5) -> List[JobPosting]:
        return [
            JobPosting(
                job_id=f"tunijobs_mock_{i}",
                title="Développeur Fullstack",
                company="Tunijobs",
                location="Sfax, Tunisia",
                description="Développement fullstack web.",
                source="tunijobs",
                source_url="https://www.tunijobs.com",
                salary_min=None,
                salary_max=None,
                job_type="CDI",
                experience_level="Junior",
                posted_date=None,
                skills=["JavaScript", "React", "Node.js"],
            )
            for i in range(limit)
        ]
