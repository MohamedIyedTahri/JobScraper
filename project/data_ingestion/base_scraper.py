"""
Base Scraper Class

Provides common interface for all job board scrapers.
"""

import logging
import time
import hashlib
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from datetime import datetime, UTC
from dataclasses import dataclass, asdict

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class JobPosting:
    """Standard job posting data structure."""
    
    job_id: str
    title: str
    company: str
    location: str
    description: str
    source: str
    source_url: str
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    job_type: Optional[str] = None  # Full-time, Part-time, Contract
    experience_level: Optional[str] = None  # Entry, Mid, Senior
    posted_date: Optional[str] = None
    skills: List[str] = None
    scraped_at: str = None
    
    def __post_init__(self):
        """Set default values after initialization."""
        if self.skills is None:
            self.skills = []
        if self.scraped_at is None:
            self.scraped_at = datetime.now(UTC).isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)
    
    def get_hash(self) -> str:
        """Generate MD5 hash for deduplication."""
        content = f"{self.title}_{self.company}_{self.source}"
        return hashlib.md5(content.encode()).hexdigest()


class BaseScraper(ABC):
    """
    Abstract base class for all job board scrapers.
    
    Provides common functionality:
    - Rate limiting
    - Error handling
    - Logging
    - Deduplication checks
    """
    
    def __init__(
        self,
        source_name: str,
        rate_limit: float = 1.0,
        timeout: int = 30,
        max_retries: int = 3
    ):
        """
        Initialize scraper.
        
        Args:
            source_name: Name of the job source
            rate_limit: Minimum seconds between requests
            timeout: Request timeout in seconds
            max_retries: Maximum retries on failure
        """
        self.source_name = source_name
        self.rate_limit = rate_limit
        self.timeout = timeout
        self.max_retries = max_retries
        self.logger = logging.getLogger(f"{__name__}.{source_name}")
        self.last_request_time = 0
    
    @abstractmethod
    def fetch_jobs(self, **kwargs) -> List[JobPosting]:
        """
        Fetch jobs from the source.
        
        Must be implemented by subclasses.
        
        Returns:
            List of JobPosting objects
        """
        pass
    
    @abstractmethod
    def parse_job(self, raw_job: Dict[str, Any]) -> JobPosting:
        """
        Parse raw job data to JobPosting format.
        
        Must be implemented by subclasses.
        
        Args:
            raw_job: Raw job data from source
        
        Returns:
            JobPosting object
        """
        pass
    
    def _apply_rate_limit(self) -> None:
        """Apply rate limiting between requests."""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.rate_limit:
            sleep_time = self.rate_limit - elapsed
            self.logger.debug(f"Rate limiting: sleeping {sleep_time:.2f}s")
            time.sleep(sleep_time)
        self.last_request_time = time.time()
    
    def _retry_with_backoff(self, func, *args, **kwargs) -> Any:
        """
        Execute function with exponential backoff retry logic.
        
        Args:
            func: Function to execute
            *args, **kwargs: Arguments to function
        
        Returns:
            Function result
        
        Raises:
            Exception: If all retries fail
        """
        for attempt in range(self.max_retries):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                if attempt == self.max_retries - 1:
                    self.logger.error(f"Failed after {self.max_retries} attempts: {e}")
                    raise
                
                wait_time = 2 ** attempt  # Exponential backoff: 1s, 2s, 4s
                self.logger.warning(
                    f"Attempt {attempt + 1} failed: {e}. "
                    f"Retrying in {wait_time}s..."
                )
                time.sleep(wait_time)
    
    def _deduplicate_jobs(
        self,
        jobs: List[JobPosting],
        existing_hashes: Optional[set] = None
    ) -> List[JobPosting]:
        """
        Remove duplicate jobs based on hash.
        
        Args:
            jobs: List of JobPosting objects
            existing_hashes: Set of existing job hashes (for DB comparison)
        
        Returns:
            Deduplicated list of JobPosting objects
        """
        if existing_hashes is None:
            existing_hashes = set()
        
        seen = set()
        unique_jobs = []
        
        for job in jobs:
            job_hash = job.get_hash()
            
            if job_hash in seen or job_hash in existing_hashes:
                self.logger.debug(f"Skipping duplicate: {job.title} at {job.company}")
                continue
            
            seen.add(job_hash)
            unique_jobs.append(job)
        
        removed = len(jobs) - len(unique_jobs)
        if removed > 0:
            self.logger.info(f"Removed {removed} duplicate jobs")
        
        return unique_jobs
    
    def log_scraping_stats(self, jobs: List[JobPosting]) -> None:
        """Log scraping statistics."""
        self.logger.info(
            f"Scraping completed for {self.source_name}: "
            f"{len(jobs)} jobs fetched"
        )
        
        if jobs:
            # Calculate stats
            locations = {}
            experience_levels = {}
            
            for job in jobs:
                locations[job.location] = locations.get(job.location, 0) + 1
                if job.experience_level:
                    exp_level = job.experience_level
                    experience_levels[exp_level] = experience_levels.get(exp_level, 0) + 1
            
            self.logger.info(f"Top locations: {dict(sorted(locations.items(), key=lambda x: x[1], reverse=True)[:5])}")
            if experience_levels:
                self.logger.info(f"Experience levels: {experience_levels}")
