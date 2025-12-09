"""Unit tests for data_ingestion module (real scrapers only)."""

import sys
import unittest

sys.path.insert(0, '/home/iyedpc1/RH/project')

from data_ingestion import (
    get_scraper,
    ArbeitnowScraper,
    RemotiveScraper,
    KeejobScraper,
    TunijobsScraper,
    TunisieJobScraper,
)
from data_ingestion.base_scraper import JobPosting


class TestScraperRegistry(unittest.TestCase):
    def test_get_api_scrapers(self):
        self.assertIsInstance(get_scraper('arbeitnow'), ArbeitnowScraper)
        self.assertIsInstance(get_scraper('remotive'), RemotiveScraper)

    def test_get_tunisian_scrapers(self):
        self.assertIsInstance(get_scraper('keejob'), KeejobScraper)
        self.assertIsInstance(get_scraper('tunijobs'), TunijobsScraper)
        self.assertIsInstance(get_scraper('tunisiejob'), TunisieJobScraper)

    def test_invalid_scraper(self):
        with self.assertRaises(ValueError):
            get_scraper('invalid_source')


class TestJobPosting(unittest.TestCase):
    def test_job_posting_hash(self):
        job1 = JobPosting(
            job_id='job_123',
            title='Software Engineer',
            company='Tech Corp',
            location='San Francisco, CA',
            description='Build amazing software',
            source='indeed',
            source_url='https://indeed.com/job/123'
        )
        job2 = JobPosting(
            job_id='job_124',
            title='Software Engineer',
            company='Tech Corp',
            location='San Francisco, CA',
            description='Build amazing software (updated)',
            source='indeed',
            source_url='https://indeed.com/job/124'
        )
        self.assertEqual(job1.get_hash(), job2.get_hash())


class TestAPIScrapers(unittest.TestCase):
    def test_arbeitnow_fetch_jobs(self):
        scraper = ArbeitnowScraper()
        jobs = scraper.fetch_jobs(query='python', limit=3)
        self.assertTrue(len(jobs) > 0)
        self.assertEqual(jobs[0].source, 'arbeitnow')

    def test_remotive_fetch_jobs(self):
        scraper = RemotiveScraper()
        jobs = scraper.fetch_jobs(query='python', limit=3)
        self.assertTrue(len(jobs) > 0)
        self.assertEqual(jobs[0].source, 'remotive')


class TestTunisianScrapers(unittest.TestCase):
    def test_keejob_fetch(self):
        scraper = KeejobScraper()
        jobs = scraper.fetch_jobs(limit=2)
        self.assertTrue(len(jobs) > 0)
        self.assertEqual(jobs[0].source, 'keejob')

    def test_tunijobs_fetch(self):
        scraper = TunijobsScraper()
        jobs = scraper.fetch_jobs(limit=2)
        self.assertTrue(len(jobs) > 0)
        self.assertEqual(jobs[0].source, 'tunijobs')

    def test_tunisiejob_fetch(self):
        scraper = TunisieJobScraper()
        jobs = scraper.fetch_jobs(limit=2)
        self.assertTrue(len(jobs) > 0)
        self.assertEqual(jobs[0].source, 'tunisiejob')


if __name__ == '__main__':
    unittest.main()
