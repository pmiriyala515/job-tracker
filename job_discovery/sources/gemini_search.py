"""
Gemini AI Search Source - AI-powered job discovery

Uses Google's Gemini API with search grounding to find jobs across the web.
Searches Built In, Dice, and direct ATS pages (Greenhouse, Lever, Workday, etc).
NOTE: LinkedIn and Indeed are explicitly excluded — URLs expire, require login,
and Gemini hallucinates job IDs that no longer exist.
"""

import os
import re
import asyncio
from typing import List, Optional
from datetime import datetime
import google.generativeai as genai
from job_discovery.sources.base import APISource, Job, WorkMode
from api.providers.registry import AVAILABLE_PROVIDERS


class GeminiSearchSource(APISource):
    """AI-powered job search using Gemini with search grounding"""
    
    def __init__(self, api_key: Optional[str] = None):
        super().__init__(
            name="gemini_search",
            api_key=api_key or os.getenv("GEMINI_API_KEY"),
            base_url=""  # Not used for Gemini
        )
        
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY environment variable not set")
        
        #Configure Gemini
        genai.configure(api_key=self.api_key)
        # Note: The deprecated google.generativeai library doesn't support google_search tools
        # We'll rely on the model's natural ability to search via detailed prompts
        self.model = genai.GenerativeModel(AVAILABLE_PROVIDERS["gemini"]["default_model"])
    
    async def fetch_jobs(self, limit: int = 10) -> List[Job]:
        """
        Fetch jobs using AI search with grounding.
        
        Args:
            limit: Maximum number of jobs to fetch
            
        Returns:
            List of Job objects
        """
        jobs = []
        
        try:
            # Search for remote jobs
            remote_jobs = await self._search_remote_jobs(limit // 2)
            jobs.extend(remote_jobs)
            
            # Search for hybrid jobs in eligible cities
            hybrid_jobs = await self._search_hybrid_jobs(limit // 2)
            jobs.extend(hybrid_jobs)
            
            print(f"Gemini AI found {len(jobs)} jobs total")
            
        except Exception as e:
            print(f"Error in Gemini search: {e}")
        
        return jobs[:limit]
    
    async def _search_remote_jobs(self, limit: int) -> List[Job]:
        """Search for remote jobs using AI"""
        prompt = f"""
Find {limit} DevOps Engineer, Site Reliability Engineer (SRE), Platform Engineer,
or Cloud Engineer jobs with these criteria:

- Work Mode: Remote (USA)
- Posted: Within last 24-48 hours
- Must be remote positions allowing work from anywhere in USA
- Source from Built In, Dice, Greenhouse, Lever, Workday, BambooHR, SmartRecruiters, Ashby, or company careers pages

CRITICAL URL RULES:
- NEVER return linkedin.com or indeed.com URLs — they require login, expire quickly, and are not usable for job applications.
- Return ONLY direct company career page URLs (e.g. via Greenhouse, Lever, Workday, BambooHR, SmartRecruiters, Ashby, or the company's own /careers page).
- Only include a job if you are highly confident the URL is a real, currently-active direct job posting.

For each job, provide:
1. Job Title
2. Company Name
3. Work Mode (should be "Remote")
4. Location (should be "Remote, USA" or similar)
5. Job URL (direct link to application — NOT linkedin.com or indeed.com)
6. Brief description (1-2 sentences about the role)

Format each job as:
---
Title: [exact job title]
Company: [company name]
Work Mode: Remote
Location: [location as listed]
URL: [direct job posting URL]
Description: [brief description]
---
"""

        return await self._execute_search(prompt)

    async def _search_hybrid_jobs(self, limit: int) -> List[Job]:
        """Search for hybrid jobs in eligible cities"""
        prompt = f"""
Find {limit} DevOps Engineer, Site Reliability Engineer (SRE), Platform Engineer,
or Cloud Engineer jobs with these criteria:

- Work Mode: Hybrid OR Onsite
- Location: Atlanta, GA OR Denver, CO OR Houston, TX (metro areas)
- Posted: Within last 24-48 hours
- Source from Built In, Dice, Greenhouse, Lever, Workday, BambooHR, SmartRecruiters, Ashby, or company careers pages

CRITICAL URL RULES:
- NEVER return linkedin.com or indeed.com URLs — they require login, expire quickly, and are not usable for job applications.
- Return ONLY direct company career page URLs (e.g. via Greenhouse, Lever, Workday, BambooHR, SmartRecruiters, Ashby, or the company's own /careers page).
- Only include a job if you are highly confident the URL is a real, currently-active direct job posting.

For each job, provide:
1. Job Title
2. Company Name
3. Work Mode (Hybrid or Onsite)
4. Location (specific city)
5. Job URL (direct link to application — NOT linkedin.com or indeed.com)
6. Brief description (1-2 sentences about the role)

Format each job as:
---
Title: [exact job title]
Company: [company name]
Work Mode: [Hybrid or Onsite]
Location: [city, state]
URL: [direct job posting URL]
Description: [brief description]
---
"""

        return await self._execute_search(prompt)
    
    async def _execute_search(self, prompt: str) -> List[Job]:
        """Execute AI search and parse results"""
        jobs = []
        
        try:
            # Run in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None, 
                lambda: self.model.generate_content(prompt)
            )
            
            # Parse the AI response
            if response and response.text:
                jobs = self._parse_ai_response(response.text)
                print(f"Parsed {len(jobs)} jobs from AI response")
            
        except Exception as e:
            print(f"Error executing Gemini search: {e}")
        
        return jobs
    
    BLOCKED_URL_DOMAINS = ['linkedin.com', 'indeed.com']

    def _is_acceptable_url(self, url: str) -> bool:
        """Return False for URLs from blocked domains (LinkedIn, Indeed)."""
        return bool(url) and url.startswith('http') and not any(d in url for d in self.BLOCKED_URL_DOMAINS)

    def _parse_ai_response(self, text: str) -> List[Job]:
        """Parse AI response into Job objects"""
        jobs = []
        filtered = 0

        # Split by job delimiter
        job_blocks = text.split('---')

        for block in job_blocks:
            if not block.strip():
                continue

            try:
                job = self._parse_job_block(block)
                if job:
                    if not self._is_acceptable_url(job.url):
                        print(f"Filtered blocked URL: {job.url}")
                        filtered += 1
                        continue
                    jobs.append(job)
            except Exception as e:
                print(f"Error parsing job block: {e}")
                continue

        if filtered:
            print(f"Filtered {filtered} jobs with blocked URLs (LinkedIn/Indeed)")

        return jobs
    
    def _parse_job_block(self, block: str) -> Optional[Job]:
        """Parse a single job block into a Job object"""
        # Extract fields using regex
        title_match = re.search(r'Title:\s*(.+?)(?:\n|$)', block, re.IGNORECASE)
        company_match = re.search(r'Company:\s*(.+?)(?:\n|$)', block, re.IGNORECASE)
        work_mode_match = re.search(r'Work Mode:\s*(.+?)(?:\n|$)', block, re.IGNORECASE)
        location_match = re.search(r'Location:\s*(.+?)(?:\n|$)', block, re.IGNORECASE)
        url_match = re.search(r'URL:\s*(.+?)(?:\n|$)', block, re.IGNORECASE)
        desc_match = re.search(r'Description:\s*(.+?)(?:\n---|\n\n|$)', block, re.IGNORECASE | re.DOTALL)
        
        # Validate required fields
        if not (title_match and company_match and url_match):
            return None
        
        title = title_match.group(1).strip()
        company = company_match.group(1).strip()
        url = url_match.group(1).strip()
        
        # Optional fields
        work_mode_text = work_mode_match.group(1).strip() if work_mode_match else "Remote"
        location = location_match.group(1).strip() if location_match else "Remote, USA"
        description = desc_match.group(1).strip() if desc_match else ""
        
        # Determine work mode
        work_mode = self._parse_work_mode(work_mode_text, location)
        
        # Create Job object
        job = Job(
            title=title,
            company=company,
            url=url,
            description=description,
            source=self.name,
            location=location,
            work_mode=work_mode,
            salary_range=None,  # AI might not always find salary info
            posted_date=datetime.now(),  # Approximate since we search for recent jobs
            raw_location=location,
            raw_work_mode=work_mode_text
        )
        
        return job
    
    def _parse_work_mode(self, work_mode_text: str, location: str) -> WorkMode:
        """Parse work mode from text"""
        text = f"{work_mode_text} {location}".lower()
        
        if "remote" in text:
            return WorkMode.REMOTE
        elif "hybrid" in text:
            return WorkMode.HYBRID
        elif "onsite" in text or "on-site" in text:
            return WorkMode.ONSITE
        else:
            return WorkMode.UNKNOWN
