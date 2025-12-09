"""Remotive jobs API scraper (no API key required)."""
import logging
from typing import List, Dict, Any
import requests

from .base_scraper import BaseScraper, JobPosting

logger = logging.getLogger(__name__)


class RemotiveScraper(BaseScraper):
    """Fetch jobs from Remotive public API."""

    BASE_URL = "https://remotive.com/api/remote-jobs"

    def __init__(self, rate_limit: float = 1.0, timeout: int = 20):
        super().__init__(source_name="remotive", rate_limit=rate_limit, timeout=timeout, max_retries=3)

    def fetch_jobs(self, query: str = "", limit: int = 25, **kwargs) -> List[JobPosting]:
        self._apply_rate_limit()
        params = {}
        if query:
            params["search"] = query

        def _fetch() -> Dict[str, Any]:
            resp = requests.get(self.BASE_URL, params=params, timeout=self.timeout)
            resp.raise_for_status()
            return resp.json()

        try:
            data = self._retry_with_backoff(_fetch)
        except Exception as exc:  # pragma: no cover - network dependent
            logger.warning("Remotive API failed, using mock data. err=%s", exc)
            return self._get_mock_jobs(limit)

        jobs_raw = data.get("jobs", [])[:limit]
        parsed = [self.parse_job(j) for j in jobs_raw if j]
        unique = self._deduplicate_jobs(parsed, existing_hashes=set())
        self.log_scraping_stats(unique)
        return unique

    def parse_job(self, raw_job: Dict[str, Any]) -> JobPosting:
        return JobPosting(
            job_id=str(raw_job.get("id")),
            title=raw_job.get("title", ""),
            company=raw_job.get("company_name", ""),
            location=raw_job.get("candidate_required_location", "Remote"),
            description=raw_job.get("description", ""),
            source="remotive",
            source_url=raw_job.get("url", ""),
            salary_min=None,
            salary_max=None,
            job_type=raw_job.get("job_type"),
            experience_level=None,
            posted_date=raw_job.get("publication_date"),
            skills=[],
        )

    @staticmethod
    def _get_mock_jobs(limit: int = 5) -> List[JobPosting]:
        mock = []
        for i in range(limit):
            mock.append(
                JobPosting(
                    job_id=f"remotive_mock_{i}",
                    title="Remote Python Developer",
                    company="Remotive Co",
                    location="Remote",
                    description="Build remote-first applications.",
                    source="remotive",
                    source_url=f"https://remotive.com/job/{i}",
                    salary_min=70000,
                    salary_max=95000,
                    job_type="Full-time",
                    experience_level="Mid-level",
                    posted_date=None,
                    skills=["Python", "Django", "AWS", "REST"],
                )
            )
        return mock
