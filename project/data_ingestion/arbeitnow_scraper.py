"""Arbeitnow job API scraper (no API key required)."""
import logging
from typing import List, Dict, Any, Optional
import requests

from .base_scraper import BaseScraper, JobPosting

logger = logging.getLogger(__name__)


class ArbeitnowScraper(BaseScraper):
    """Fetch jobs from Arbeitnow public API."""

    BASE_URL = "https://arbeitnow.com/api/job-board-api"

    def __init__(self, rate_limit: float = 1.0, timeout: int = 20):
        super().__init__(source_name="arbeitnow", rate_limit=rate_limit, timeout=timeout, max_retries=3)

    def fetch_jobs(self, query: str = "", page: int = 1, limit: int = 25, **kwargs) -> List[JobPosting]:
        self._apply_rate_limit()
        params = {"page": page}
        if query:
            params["search"] = query

        def _fetch() -> Dict[str, Any]:
            resp = requests.get(self.BASE_URL, params=params, timeout=self.timeout)
            resp.raise_for_status()
            return resp.json()

        try:
            data = self._retry_with_backoff(_fetch)
        except Exception as exc:  # pragma: no cover - network dependent
            logger.warning("Arbeitnow API failed, using mock data. err=%s", exc)
            return self._get_mock_jobs(limit)

        jobs_raw = data.get("data", [])[:limit]
        parsed = [self.parse_job(j) for j in jobs_raw if j]
        unique = self._deduplicate_jobs(parsed, existing_hashes=set())
        self.log_scraping_stats(unique)
        return unique

    def parse_job(self, raw_job: Dict[str, Any]) -> JobPosting:
        salary_min = None
        salary_max = None
        if raw_job.get("salary"):
            salary_min = None
            salary_max = None

        # job_types can be missing or empty list; guard to avoid IndexError
        job_types = raw_job.get("job_types") or []
        job_type = "Remote" if raw_job.get("remote", False) else (job_types[0] if job_types else None)

        return JobPosting(
            job_id=str(raw_job.get("slug") or raw_job.get("id") or raw_job.get("title")),
            title=raw_job.get("title", ""),
            company=raw_job.get("company_name", ""),
            location=raw_job.get("location", "Remote"),
            description=raw_job.get("description", ""),
            source="arbeitnow",
            source_url=raw_job.get("url", ""),
            salary_min=salary_min,
            salary_max=salary_max,
            job_type=job_type,
            experience_level=None,
            posted_date=raw_job.get("created_at"),
            skills=raw_job.get("tags") or [],
        )

    @staticmethod
    def _get_mock_jobs(limit: int = 5) -> List[JobPosting]:
        mock = []
        for i in range(limit):
            mock.append(
                JobPosting(
                    job_id=f"arbeitnow_mock_{i}",
                    title="Python Engineer (Remote)",
                    company="Arbeitnow Corp",
                    location="Remote",
                    description="Work on backend APIs and data pipelines.",
                    source="arbeitnow",
                    source_url=f"https://arbeitnow.com/jobs/{i}",
                    salary_min=60000,
                    salary_max=90000,
                    job_type="Full-time",
                    experience_level="Mid-level",
                    posted_date=None,
                    skills=["Python", "FastAPI", "PostgreSQL", "Docker"],
                )
            )
        return mock
