"""
AI Search Source - AI-powered job discovery via OpenRouter

Uses OpenRouter (or any configured AIProvider) to search for jobs across the web.
Searches Built In, Dice, and direct ATS pages (Greenhouse, Lever, Workday, etc).
NOTE: LinkedIn and Indeed are explicitly excluded — URLs expire, require login,
and AI hallucinates job IDs that no longer exist.
"""

import asyncio
import re
from typing import List, Optional
from datetime import datetime
from job_discovery.sources.base import APISource, Job, WorkMode
from api.providers.base import AIProvider


class AISearchSource(APISource):
    """AI-powered job search using OpenRouter (or any AIProvider)"""

    def __init__(self, provider: AIProvider):
        super().__init__(
            name="ai_search",
            api_key="",   # Not used — provider handles auth
            base_url=""
        )
        self.provider = provider

    async def fetch_jobs(self, limit: int = 10) -> List[Job]:
        jobs = []

        try:
            remote_jobs = await self._search_remote_jobs(limit // 2)
            jobs.extend(remote_jobs)

            hybrid_jobs = await self._search_hybrid_jobs(limit // 2)
            jobs.extend(hybrid_jobs)

            print(f"AI Search found {len(jobs)} jobs total")

        except Exception as e:
            print(f"Error in AI search: {e}")

        return jobs[:limit]

    async def _search_remote_jobs(self, limit: int) -> List[Job]:
        prompt = f"""Find {limit} jobs matching these role types:
DevOps Engineer, Site Reliability Engineer (SRE), Platform Engineer, Cloud Engineer,
Infrastructure Engineer, Observability Engineer, DevSecOps Engineer, MLOps Engineer,
Staff Software Engineer (with platform, infrastructure, or SRE team focus)

Criteria:
- Work Mode: Remote (USA)
- Posted: Within last 24-48 hours
- Must be remote positions allowing work from anywhere in USA
- Source from Built In, Dice, Greenhouse, Lever, Workday, BambooHR, SmartRecruiters, Ashby, or company careers pages

For 'Staff Software Engineer' roles, only include ones where the team or sub-title explicitly indicates infrastructure, platform, observability, SRE, or Kubernetes focus.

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
        prompt = f"""Find {limit} jobs matching these role types:
DevOps Engineer, Site Reliability Engineer (SRE), Platform Engineer, Cloud Engineer,
Infrastructure Engineer, Observability Engineer, DevSecOps Engineer, MLOps Engineer,
Staff Software Engineer (with platform, infrastructure, or SRE team focus)

Criteria:
- Work Mode: Hybrid OR Onsite
- Location: Atlanta, GA OR Denver, CO OR Houston, TX (metro areas)
- Posted: Within last 24-48 hours
- Source from Built In, Dice, Greenhouse, Lever, Workday, BambooHR, SmartRecruiters, Ashby, or company careers pages

For 'Staff Software Engineer' roles, only include ones where the team or sub-title explicitly indicates infrastructure, platform, observability, SRE, or Kubernetes focus.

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
        jobs = []

        try:
            loop = asyncio.get_event_loop()
            response_text = await loop.run_in_executor(
                None,
                lambda: self.provider.generate(prompt)
            )

            if response_text:
                jobs = self._parse_ai_response(response_text)
                print(f"Parsed {len(jobs)} jobs from AI response")

        except Exception as e:
            print(f"Error executing AI search: {e}")

        return jobs

    BLOCKED_URL_DOMAINS = ['linkedin.com', 'indeed.com']

    def _is_acceptable_url(self, url: str) -> bool:
        return bool(url) and url.startswith('http') and not any(d in url for d in self.BLOCKED_URL_DOMAINS)

    def _parse_ai_response(self, text: str) -> List[Job]:
        jobs = []
        filtered = 0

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
        title_match = re.search(r'Title:\s*(.+?)(?:\n|$)', block, re.IGNORECASE)
        company_match = re.search(r'Company:\s*(.+?)(?:\n|$)', block, re.IGNORECASE)
        work_mode_match = re.search(r'Work Mode:\s*(.+?)(?:\n|$)', block, re.IGNORECASE)
        location_match = re.search(r'Location:\s*(.+?)(?:\n|$)', block, re.IGNORECASE)
        url_match = re.search(r'URL:\s*(.+?)(?:\n|$)', block, re.IGNORECASE)
        desc_match = re.search(r'Description:\s*(.+?)(?:\n---|\n\n|$)', block, re.IGNORECASE | re.DOTALL)

        if not (title_match and company_match and url_match):
            return None

        title = title_match.group(1).strip()
        company = company_match.group(1).strip()
        url = url_match.group(1).strip()

        work_mode_text = work_mode_match.group(1).strip() if work_mode_match else "Remote"
        location = location_match.group(1).strip() if location_match else "Remote, USA"
        description = desc_match.group(1).strip() if desc_match else ""

        work_mode = self._parse_work_mode(work_mode_text, location)

        return Job(
            title=title,
            company=company,
            url=url,
            description=description,
            source=self.name,
            location=location,
            work_mode=work_mode,
            salary_range=None,
            posted_date=datetime.now(),
            raw_location=location,
            raw_work_mode=work_mode_text
        )

    def _parse_work_mode(self, work_mode_text: str, location: str) -> WorkMode:
        text = f"{work_mode_text} {location}".lower()

        if "remote" in text:
            return WorkMode.REMOTE
        elif "hybrid" in text:
            return WorkMode.HYBRID
        elif "onsite" in text or "on-site" in text:
            return WorkMode.ONSITE
        else:
            return WorkMode.UNKNOWN
