"""Keejob scraper (lightweight HTML with graceful fallback).

Note: Keejob uses client-side JavaScript to render job listings.
Static HTML scraping returns no jobs. Future enhancement could use
Selenium/Playwright for JS rendering, or integrate with Keejob API if available.
"""
import logging
from typing import List
import requests
from bs4 import BeautifulSoup

from .base_scraper import BaseScraper, JobPosting

logger = logging.getLogger(__name__)


class KeejobScraper(BaseScraper):
    """Fetch jobs from Keejob (Tunisia).
    
    Current limitation: Site uses JS rendering; scraper returns mock fallback.
    DOM selectors attempted:
    - div.job-card (not found)
    - div.result-item (not found)
    - Links with /emploi/ or /offre/ (not found in static HTML)
    """

    BASE_URL = "https://www.keejob.com/offres-emploi/"

    def __init__(self, rate_limit: float = 2.0, timeout: int = 20):
        super().__init__(source_name="keejob", rate_limit=rate_limit, timeout=timeout, max_retries=3)

    def parse_job(self, raw_job):
        if isinstance(raw_job, JobPosting):
            return raw_job
        return JobPosting(
            job_id=raw_job.get("job_id") or raw_job.get("id") or raw_job.get("url", ""),
            title=raw_job.get("title", ""),
            company=raw_job.get("company", ""),
            location=raw_job.get("location", "Tunisia"),
            description=raw_job.get("description", ""),
            source="keejob",
            source_url=raw_job.get("source_url") or raw_job.get("url", ""),
            salary_min=raw_job.get("salary_min"),
            salary_max=raw_job.get("salary_max"),
            job_type=raw_job.get("job_type"),
            experience_level=raw_job.get("experience_level"),
            posted_date=raw_job.get("posted_date"),
            skills=raw_job.get("skills", []),
        )

    def fetch_jobs(self, query: str = "", limit: int = 20, **kwargs) -> List[JobPosting]:
        """Fetch jobs from Keejob.
        
        Attempts dynamic scraping with Selenium first, then falls back to
        static HTML parsing or mock data.
        """
        self._apply_rate_limit()
        params = {"keywords": query} if query else {}
        url = f"{self.BASE_URL}?keywords={query}" if query else self.BASE_URL

        # Try Selenium for JS-rendered content
        try:
            from .selenium_helper import get_dynamic_html
            logger.info("Attempting Selenium scraping for Keejob")
            html = get_dynamic_html(url, wait_selector="article, h2 a", timeout=15)
            
            if html:
                soup = BeautifulSoup(html, "html.parser")
                cards = soup.select("article")
                
                if cards:
                    logger.info(f"Keejob: Found {len(cards)} job articles via Selenium")
                    jobs = []
                    for card in cards[:limit]:
                        # Title in <h2><a>
                        title_el = card.select_one("h2 a")
                        title = title_el.get_text(strip=True) if title_el else ""
                        url_path = title_el.get("href", "") if title_el else ""
                        if url_path and not url_path.startswith("http"):
                            url_path = f"https://www.keejob.com{url_path}"

                        # Company appears as first <p> text (line before description)
                        p_tags = card.select("p")
                        company = p_tags[0].get_text(strip=True) if p_tags else ""
                        # Description is next paragraph if present
                        description = p_tags[1].get_text(strip=True) if len(p_tags) > 1 else ""

                        # Spans contain metadata: [category, salary, location, date, CTA]
                        span_texts = [s.get_text(strip=True) for s in card.select("span")]
                        salary = None
                        location = "Tunisia"
                        posted_date = None
                        job_type = None
                        if span_texts:
                            # Salary usually at index 1 if contains TND or digits
                            for txt in span_texts:
                                if any(c.isdigit() for c in txt) and ("TND" in txt or "-" in txt):
                                    salary = txt
                                    break
                            # Location typically includes a comma or capitalized city name
                            for txt in span_texts:
                                if "," in txt or txt.istitle():
                                    location = txt
                                    break
                            # Date often looks like '5 décembre 2025'
                            for txt in span_texts:
                                if any(ch.isdigit() for ch in txt) and any(m in txt.lower() for m in ["jan", "fév", "mar", "avr", "mai", "jun", "jui", "ao", "sep", "oct", "nov", "déc", "dec"]):
                                    posted_date = txt
                                    break
                            # Category as job_type (first span if not salary/location/date)
                            for txt in span_texts:
                                if txt not in {salary, location, posted_date}:
                                    job_type = txt
                                    break

                        if title:
                            jobs.append(
                                JobPosting(
                                    job_id=url_path or title,
                                    title=title,
                                    company=company,
                                    location=location,
                                    description=description,
                                    source="keejob",
                                    source_url=url_path,
                                    salary_min=None,
                                    salary_max=None,
                                    job_type=job_type,
                                    experience_level=None,
                                    posted_date=posted_date,
                                    skills=[],
                                )
                            )
                    
                    if jobs:
                        unique = self._deduplicate_jobs(jobs, existing_hashes=set())
                        self.log_scraping_stats(unique)
                        return unique
                else:
                    logger.info("Keejob: Selenium returned HTML but no job cards found")
        except ImportError:
            logger.info("Selenium not installed, falling back to static HTML")
        except Exception as exc:
            logger.info(f"Selenium scraping failed for Keejob: {type(exc).__name__}: {exc}")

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
            
            # Try multiple selector patterns (as of Dec 2025, none work for JS-rendered content)
            cards = (
                soup.select("div.job-card") or 
                soup.select("div.result-item") or
                soup.select("article.job") or
                soup.select("li.job-listing")
            )
            
            if not cards:
                logger.info("Keejob: no job cards found in static HTML (JS-rendered content)")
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
                        source="keejob",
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
            logger.info("Keejob scraping failed (expected for JS-rendered site), using mock data. err=%s", exc)
            return self._get_mock_jobs(limit)

    @staticmethod
    def _get_mock_jobs(limit: int = 5) -> List[JobPosting]:
        return [
            JobPosting(
                job_id=f"keejob_mock_{i}",
                title="Développeur Python",
                company="Keejob",
                location="Tunis, Tunisia",
                description="Développement d'applications Python.",
                source="keejob",
                source_url="https://www.keejob.com",
                salary_min=None,
                salary_max=None,
                job_type="CDI",
                experience_level="Intermédiaire",
                posted_date=None,
                skills=["Python", "Django", "PostgreSQL"],
            )
            for i in range(limit)
        ]
