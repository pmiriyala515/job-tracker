"""
Adzuna API Integration

Adzuna is a job search engine with a free API tier.
API Docs: https://developer.adzuna.com/
"""

import requests
import asyncio
import re
from typing import List, Optional
from datetime import datetime
from job_discovery.sources.base import APISource, Job, WorkMode


class AdzunaSource(APISource):
    """Adzuna API job source"""
    
    def __init__(self, app_id: str, app_key: str):
        super().__init__(
            name="adzuna",
            api_key=app_key,
            base_url="https://api.adzuna.com/v1/api"
        )
        self.app_id = app_id
        self.app_key = app_key
        self.country = "us"  # United States
    
    async def fetch_jobs(self, limit: int = 50) -> List[Job]:
        """
        Fetch jobs from Adzuna API.
        
        Args:
            limit: Maximum number of jobs to fetch
            
        Returns:
            List of Job objects
        """
        jobs = []
        
        # Search queries for target roles
        queries = [
            "devops engineer",
            "site reliability engineer",
            "platform engineer",
            "cloud engineer"
        ]
        
        try:
            for query in queries:
                # Adzuna API endpoint
                url = f"{self.base_url}/jobs/{self.country}/search/1"
                
                params = {
                    "app_id": self.app_id,
                    "app_key": self.app_key,
                    "results_per_page": min(limit // len(queries), 50),
                    "what": query,
                    "content-type": "application/json"
                }
                
                # Make request
                response = requests.get(url, params=params, timeout=10)
                response.raise_for_status()
                
                data = response.json()
                
                # Parse jobs
                for job_data in data.get("results", []):
                    job = self._parse_job(job_data)
                    if job:
                        jobs.append(job)
                
                # Add delay to be polite
                await asyncio.sleep(self.rate_limit_delay)
                
                if len(jobs) >= limit:
                    break
            
        except requests.RequestException as e:
            print(f"Error fetching from Adzuna: {e}")
        
        return jobs[:limit]
    
    def _parse_job(self, data: dict) -> Optional[Job]:
        """
        Parse Adzuna job data into Job object.
        
        Args:
            data: Raw job data from Adzuna API
            
        Returns:
            Job object or None if parsing fails
        """
        try:
            # Extract fields
            title = data.get("title", "")
            company = data.get("company", {}).get("display_name", "Unknown")
            url = data.get("redirect_url", "")
            description = data.get("description", "")
            
            # Location
            location_data = data.get("location", {})
            location = location_data.get("display_name", "")
            
            # Determine work mode from description/location
            work_mode = self._determine_work_mode(description, location)
            
            # Salary
            salary_min = data.get("salary_min")
            salary_max = data.get("salary_max")
            salary_range = None
            if salary_min and salary_max:
                salary_range = f"${int(salary_min):,} - ${int(salary_max):,}"
            
            # Posted date
            posted_date = None
            if data.get("created"):
                try:
                    posted_date = datetime.fromisoformat(
                        data["created"].replace("Z", "+00:00")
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
                work_mode=work_mode,
                salary_range=salary_range,
                posted_date=posted_date,
                raw_location=location,
                raw_work_mode=self._extract_work_mode_text(description, location)
            )
            
            return job
            
        except Exception as e:
            print(f"Error parsing Adzuna job: {e}")
            return None
    
    def _determine_work_mode(self, description: str, location: str) -> WorkMode:
        """Determine work mode from description and location"""
        # Prioritize location field as it's more reliable
        location_lower = location.lower()
        description_lower = description.lower()
        
        # Check location first (more reliable)
        if any(word in location_lower for word in ["remote", "work from home", "anywhere"]):
            return WorkMode.REMOTE
        
        # Then check for explicit work mode patterns in description
        # Be more specific with patterns to avoid false positives
        if re.search(r'\b(fully remote|100% remote|work from (home|anywhere)|remote (work|position|job|role))\b', description_lower):
            return WorkMode.REMOTE
        
        # Only classify as hybrid if clear hybrid work patterns exist
        if re.search(r'\b(hybrid work|hybrid role|hybrid position|hybrid schedule|days? (in|at) (the )?office)\b', description_lower):
            return WorkMode.HYBRID
        
        # Check for onsite
        if re.search(r'\b(on-?site|office-?based|in-?office)\b', description_lower):
            return WorkMode.ONSITE
        
        # Fallback: if just "remote" appears anywhere, assume remote
        if "remote" in description_lower or "remote" in location_lower:
            return WorkMode.REMOTE
        
        return WorkMode.UNKNOWN
    
    def _extract_work_mode_text(self, description: str, location: str) -> str:
        """Extract work mode text for raw_work_mode field"""
        mode = self._determine_work_mode(description, location)
        
        if mode == WorkMode.REMOTE:
            return "Remote"
        elif mode == WorkMode.HYBRID:
            return "Hybrid"
        elif mode == WorkMode.ONSITE:
            return "On-site"
        else:
            return "Unknown"
