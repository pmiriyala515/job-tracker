"""
Job Discovery - Base Classes and Data Models

This module defines the core abstractions for job discovery sources.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List
from enum import Enum


class WorkMode(str, Enum):
    """Work mode enumeration"""
    REMOTE = "remote"
    HYBRID = "hybrid"
    ONSITE = "onsite"
    UNKNOWN = "unknown"


class EligibilityStatus(str, Enum):
    """Eligibility status for jobs"""
    ELIGIBLE = "eligible"
    SKIPPED = "skipped"
    BLOCKED = "blocked"


@dataclass
class Job:
    """Standard job data model"""
    # Required fields
    title: str
    company: str
    url: str
    description: str
    source: str  # e.g., 'remotive', 'adzuna', 'greenhouse_scraper'
    
    # Optional fields
    location: Optional[str] = None
    work_mode: Optional[WorkMode] = WorkMode.UNKNOWN
    salary_range: Optional[str] = None
    posted_date: Optional[datetime] = None
    
    # Raw fields (for debugging/analysis)
    raw_location: Optional[str] = None
    raw_work_mode: Optional[str] = None
    
    # Eligibility tracking
    eligibility_status: EligibilityStatus = EligibilityStatus.ELIGIBLE
    skip_reason: Optional[str] = None
    
    # Discovery metadata
    discovered_date: datetime = None
    
    def __post_init__(self):
        if self.discovered_date is None:
            self.discovered_date = datetime.now()


class JobSource(ABC):
    """Abstract base class for job sources"""
    
    def __init__(self, name: str):
        self.name = name
        self.enabled = True
    
    @abstractmethod
    async def fetch_jobs(self, limit: int = 50) -> List[Job]:
        """
        Fetch jobs from this source.
        
        Args:
            limit: Maximum number of jobs to fetch
            
        Returns:
            List of Job objects
        """
        pass
    
    @abstractmethod
    def get_source_info(self) -> dict:
        """
        Get information about this source.
        
        Returns:
            Dictionary with source metadata (name, type, rate_limit, etc.)
        """
        pass


class APISource(JobSource):
    """Base class for API-based job sources"""
    
    def __init__(self, name: str, api_key: Optional[str] = None, base_url: str = ""):
        super().__init__(name)
        self.api_key = api_key
        self.base_url = base_url
        self.rate_limit_delay = 1.0  # seconds between requests
    
    def get_source_info(self) -> dict:
        return {
            "name": self.name,
            "type": "api",
            "base_url": self.base_url,
            "has_api_key": self.api_key is not None,
            "rate_limit_delay": self.rate_limit_delay
        }


class ScraperSource(JobSource):
    """Base class for web scraping job sources"""
    
    def __init__(self, name: str, target_urls: List[str]):
        super().__init__(name)
        self.target_urls = target_urls
        self.delay_between_requests = 2.0  # Polite scraping delay
        self.user_agent = "JobDiscoveryBot/1.0 (Job Application Tracker)"
    
    def get_source_info(self) -> dict:
        return {
            "name": self.name,
            "type": "scraper",
            "target_urls": self.target_urls,
            "delay": self.delay_between_requests,
            "user_agent": self.user_agent
        }
