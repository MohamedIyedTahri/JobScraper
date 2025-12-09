"""
Data Ingestion Module

Provides modular scrapers for various job boards and training platforms.
Each scraper returns data in a consistent format.
"""

from .arbeitnow_scraper import ArbeitnowScraper
from .remotive_scraper import RemotiveScraper
from .keejob_scraper import KeejobScraper
from .tunijobs_scraper import TunijobsScraper
from .tunisiejob_scraper import TunisieJobScraper

# Only real, working scrapers are exported/registered
__all__ = [
    'ArbeitnowScraper',
    'RemotiveScraper',
    'KeejobScraper',
    'TunijobsScraper',
    'TunisieJobScraper',
]

# Scraper registry for easy access (mock/offline removed)
SCRAPER_REGISTRY = {
    'arbeitnow': ArbeitnowScraper,
    'remotive': RemotiveScraper,
    'keejob': KeejobScraper,
    'tunijobs': TunijobsScraper,
    'tunisiejob': TunisieJobScraper,
}


def get_scraper(source_name: str):
    """
    Get a scraper instance by source name.
    
    Args:
        source_name: Name of the job source ('training' plus enabled APIs)
    
    Returns:
        Scraper instance
    
    Raises:
        ValueError: If source_name is not registered
    """
    if source_name not in SCRAPER_REGISTRY:
        raise ValueError(
            f"Unknown scraper: {source_name}. "
            f"Available: {list(SCRAPER_REGISTRY.keys())}"
        )
    
    return SCRAPER_REGISTRY[source_name]()
