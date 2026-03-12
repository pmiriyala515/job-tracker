"""
Remotive API Integration

Remotive is a free API for remote job listings.
API Docs: https://remotive.com/api-documentation
"""

import requests
import asyncio
from typing import List
from datetime import datetime
from job_discovery.sources.base import APISource, Job, WorkMode


class RemotiveSource(APISource):
    """Remotive API job source"""
    
    def __init__(self):
        super().__init__(
            name="remotive",
            base_url="https://remotive.com/api"
        )
        self.category = "software-dev"  # Remotive category for dev jobs
    
    async def fetch_jobs(self, limit: int = 50) -> List[Job]:
        """
        Fetch jobs from Remotive API.
        
        Args:
            limit: Maximum number of jobs to fetch
            
        Returns:
            List of Job objects
        """
        jobs = []
        
        try:
            # Remotive API endpoint
            url = f"{self.base_url}/remote-jobs?category={self.category}&limit={limit}"
            
            # Make request
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            # Parse jobs
            for job_data in data.get("jobs", [])[:limit]:
                job = self._parse_job(job_data)
                if job:
                    jobs.append(job)
            
            # Add delay to be polite
            await asyncio.sleep(self.rate_limit_delay)
            
        except requests.RequestException as e:
            print(f"Error fetching from Remotive: {e}")
        
        return jobs
    
    def _parse_job(self, data: dict) -> Job:
        """
        Parse Remotive job data into Job object.
        
        Args:
            data: Raw job data from Remotive API
            
        Returns:
            Job object or None if parsing fails
        """
        try:
            # Extract fields
            title = data.get("title", "")
            company = data.get("company_name", "")
            url = data.get("url", "")
            description = data.get("description", "")
            
            # Remotive jobs are all remote
            location = data.get("candidate_required_location", "Remote")
            
            # Parse salary if available
            salary_range = data.get("salary", "")
            
            # Parse posted date
            posted_date = None
            if data.get("publication_date"):
                try:
                    posted_date = datetime.fromisoformat(
                        data["publication_date"].replace("Z", "+00:00")
                    )
                except:
                    pass
            
            # Create Job object
            job = Job(
                title=title,
                company=company,
                url=url,
                description=description,
                source=self.name,
                location=location,
                work_mode=WorkMode.REMOTE,
                salary_range=salary_range if salary_range else None,
                posted_date=posted_date,
                raw_location=location,
                raw_work_mode="Remote"
            )
            
            return job
            
        except Exception as e:
            print(f"Error parsing Remotive job: {e}")
            return None
