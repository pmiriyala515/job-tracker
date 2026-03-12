"""
Greenhouse ATS Scraper

Greenhouse is a popular Applicant Tracking System used by many companies.
Their job boards have a public API that doesn't require authentication.
"""

import requests
import asyncio
from typing import List, Optional
from datetime import datetime
from bs4 import BeautifulSoup
from job_discovery.sources.base import ScraperSource, Job, WorkMode


class GreenhouseSource(ScraperSource):
    """Greenhouse ATS scraper"""
    
    # List of companies using Greenhouse (can be expanded)
    DEFAULT_COMPANIES = [
        "airbnb",
        "doordash",
        "stripe",
        "coinbase",
        "robinhood",
        "databricks",
        "figma",
        "notion",
        "airtable",
        "plaid"
    ]
    
    def __init__(self, companies: Optional[List[str]] = None):
        # Build target URLs for each company
        companies = companies or self.DEFAULT_COMPANIES
        target_urls = [
            f"https://boards.greenhouse.io/{company}/jobs"
            for company in companies
        ]
        
        super().__init__(
            name="greenhouse_scraper",
            target_urls=target_urls
        )
        self.companies = companies
    
    async def fetch_jobs(self, limit: int = 50) -> List[Job]:
        """
        Fetch jobs from Greenhouse boards.
        
        Args:
            limit: Maximum number of jobs to fetch
            
        Returns:
            List of Job objects
        """
        jobs = []
        
        try:
            for company, url in zip(self.companies, self.target_urls):
                if len(jobs) >= limit:
                    break
                
                print(f"Scraping Greenhouse board for {company}...")
                
                # Fetch company's job board
                company_jobs = await self._scrape_company_board(company, url)
                jobs.extend(company_jobs)
                
                # Polite delay between companies
                await asyncio.sleep(self.delay_between_requests)
            
        except Exception as e:
            print(f"Error fetching from Greenhouse: {e}")
        
        return jobs[:limit]
    
    async def _scrape_company_board(self, company: str, url: str) -> List[Job]:
        """Scrape a single company's Greenhouse board"""
        jobs = []
        
        try:
            # Greenhouse has a JSON API endpoint
            # Use boards-api.greenhouse.io instead of boards.greenhouse.io
            api_url = f"https://boards-api.greenhouse.io/v1/boards/{company}/jobs"
            
            headers = {
                "User-Agent": self.user_agent
            }
            
            response = requests.get(api_url, headers=headers, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            # Parse jobs from JSON
            for job_data in data.get("jobs", []):
                job = self._parse_job(job_data, company)
                if job:
                    jobs.append(job)
            
        except requests.RequestException as e:
            # Silently skip companies that don't use Greenhouse or have private boards
            pass
        except Exception as e:
            print(f"Error parsing {company} jobs: {e}")
        
        return jobs
    
    def _parse_job(self, data: dict, company: str) -> Optional[Job]:
        """Parse Greenhouse job data"""
        try:
            title = data.get("title", "")
            job_id = data.get("id", "")
            absolute_url = data.get("absolute_url", "")
            
            # Location
            location = data.get("location", {}).get("name", "")
            
            # Determine work mode
            work_mode = self._determine_work_mode(location, title)
            
            # Metadata
            updated_at = data.get("updated_at")
            posted_date = None
            if updated_at:
                try:
                    posted_date = datetime.fromisoformat(
                        updated_at.replace("Z", "+00:00")
                    )
                except:
                    pass
            
            # Create Job object
            # Note: Greenhouse JSON doesn't include full description
            # We'd need to scrape individual job pages for that
            job = Job(
                title=title,
                company=company.replace("-", " ").title(),
                url=absolute_url,
                description=f"Job at {company} - {title}",  # Placeholder
                source=self.name,
                location=location,
                work_mode=work_mode,
                posted_date=posted_date,
                raw_location=location,
                raw_work_mode=location  # Greenhouse includes work mode in location
            )
            
            return job
            
        except Exception as e:
            print(f"Error parsing Greenhouse job: {e}")
            return None
    
    def _determine_work_mode(self, location: str, title: str) -> WorkMode:
        """Determine work mode from location string"""
        location_lower = location.lower()
        
        if "remote" in location_lower:
            return WorkMode.REMOTE
        elif "hybrid" in location_lower:
            return WorkMode.HYBRID
        else:
            # If specific city mentioned, assume onsite/hybrid
            return WorkMode.ONSITE
