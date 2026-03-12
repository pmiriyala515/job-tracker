"""
Job Discovery Service

Orchestrates job discovery from multiple sources, applies filters, and saves to database.
"""

import asyncio
import sqlite3
import re
from typing import List, Dict
from datetime import datetime
from html import unescape
from job_discovery.sources.remotive import RemotiveSource
from job_discovery.filters.eligibility import EligibilityFilter
from job_discovery.filters.role_matcher import RoleMatcher
from job_discovery.deduplication import JobDeduplicator
from job_discovery.sources.base import Job, EligibilityStatus


def sanitize_html(html_text: str) -> str:
    """
    Convert HTML to clean plain text.
    
    Args:
        html_text: HTML string
        
    Returns:
        Clean plain text with basic formatting preserved
    """
    if not html_text:
        return ""
    
    # Unescape HTML entities first
    text = unescape(html_text)
    
    # Replace common block elements with newlines
    text = re.sub(r'</?(div|p|br|h[1-6]|li|tr)[^>]*>', '\n', text, flags=re.IGNORECASE)
    
    # Remove all other HTML tags
    text = re.sub(r'<[^>]+>', '', text)
    
    # Clean up excessive whitespace
    text = re.sub(r'\n\s*\n+', '\n\n', text)  # Multiple newlines to double
    text = re.sub(r'[ \t]+', ' ', text)  # Multiple spaces to single
    text = text.strip()
    
    return text


class DiscoveryService:
    """Manages job discovery process"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.sources = {}
        self._initialize_sources()
        self.eligibility_filter = EligibilityFilter()
        self.role_matcher = RoleMatcher()
    
    def _initialize_sources(self):
        """Initialize job sources based on configuration"""
        from job_discovery import config
        from job_discovery.sources.adzuna import AdzunaSource
        from job_discovery.sources.greenhouse import GreenhouseSource
        
        # Always add Remotive (free, no API key needed)
        self.sources["remotive"] = RemotiveSource()
        
        # Add Adzuna if credentials are provided
        if config.ADZUNA_APP_ID and config.ADZUNA_APP_KEY:
            self.sources["adzuna"] = AdzunaSource(
                app_id=config.ADZUNA_APP_ID,
                app_key=config.ADZUNA_APP_KEY
            )
        
        # Add Greenhouse scraper
        self.sources["greenhouse"] = GreenhouseSource(
            companies=config.GREENHOUSE_COMPANIES
        )
        
        # Add AI Search using DB-configured provider (OpenRouter by default)
        try:
            conn = sqlite3.connect(self.db_path)
            row = conn.execute("SELECT value FROM settings WHERE key='ai_provider'").fetchone()
            provider_name = row[0] if row else "openrouter"
            row = conn.execute("SELECT value FROM settings WHERE key='ai_model'").fetchone()
            model_name = row[0] if row else "meta-llama/llama-3.1-8b-instruct"
            conn.close()
            from api.providers.registry import get_provider
            ai_provider = get_provider(provider_name, model_name)
            from job_discovery.sources.ai_search import AISearchSource
            self.sources["ai_search"] = AISearchSource(provider=ai_provider)
            print(f"✅ AI Search enabled ({provider_name}/{model_name})")
        except Exception as e:
            print(f"⚠️ Could not initialize AI Search: {e}")
    
    async def discover_jobs(self, sources: List[str] = None, limit_per_source: int = 50) -> Dict:
        """
        Run job discovery from specified sources.
        
        Args:
            sources: List of source names to use (None = all enabled)
            limit_per_source: Max jobs to fetch per source
            
        Returns:
            Dictionary with discovery results
        """
        if sources is None:
            sources = list(self.sources.keys())
        
        results = {
            "total_fetched": 0,
            "role_matched": 0,
            "eligible": 0,
            "skipped": 0,
            "duplicates": 0,
            "saved": 0,
            "sources": {}
        }
        
        # Load existing jobs for deduplication
        existing_jobs = self._load_existing_jobs()
        deduplicator = JobDeduplicator(existing_jobs)
        
        all_jobs = []
        
        # Fetch from each source
        for source_name in sources:
            if source_name not in self.sources:
                continue
            
            source = self.sources[source_name]
            print(f"Fetching from {source_name}...")
            
            jobs = await source.fetch_jobs(limit=limit_per_source)
            results["sources"][source_name] = len(jobs)
            results["total_fetched"] += len(jobs)
            
            all_jobs.extend(jobs)
        
        # Filter by role
        role_matched_jobs = [job for job in all_jobs if self.role_matcher.matches_target_role(job.title)]
        results["role_matched"] = len(role_matched_jobs)
        
        # Apply eligibility filter
        for job in role_matched_jobs:
            self.eligibility_filter.filter_job(job)
        
        # Filter duplicates
        unique_jobs = deduplicator.filter_duplicates(role_matched_jobs)
        results["duplicates"] = len(role_matched_jobs) - len(unique_jobs)
        
        # Count eligible vs skipped
        eligible_jobs = [j for j in unique_jobs if j.eligibility_status == EligibilityStatus.ELIGIBLE]
        skipped_jobs = [j for j in unique_jobs if j.eligibility_status == EligibilityStatus.SKIPPED]
        
        results["eligible"] = len(eligible_jobs)
        results["skipped"] = len(skipped_jobs)
        
        # Save to database
        saved_count = self._save_jobs(unique_jobs)
        results["saved"] = saved_count
        
        return results
    
    def _load_existing_jobs(self) -> List[Job]:
        """Load existing jobs from database for deduplication"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT company, role, job_url, description
            FROM jobs
            WHERE job_url IS NOT NULL
        """)
        
        jobs = []
        for row in cursor.fetchall():
            job = Job(
                title=row[1],
                company=row[0],
                url=row[2],
                description=row[3] or "",
                source="database"
            )
            jobs.append(job)
        
        conn.close()
        return jobs
    
    def _save_jobs(self, jobs: List[Job]) -> int:
        """Save jobs to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        saved_count = 0
        
        for job in jobs:
            try:
                # Determine status and reason based on eligibility
                if job.eligibility_status == EligibilityStatus.ELIGIBLE:
                    status = "new_listing"
                    # If skip_reason starts with ⚠️, it's an eligibility warning, not a skip
                    if job.skip_reason and job.skip_reason.startswith("⚠️"):
                        eligibility_reason = job.skip_reason
                        skip_reason = None
                    else:
                        eligibility_reason = None
                        skip_reason = None
                else:
                    status = "skipped"
                    eligibility_reason = None
                    skip_reason = job.skip_reason
                
                # Sanitize HTML in description
                clean_description = sanitize_html(job.description) if job.description else None
                
                cursor.execute("""
                    INSERT INTO jobs (
                        company, role, location, work_mode, job_url,
                        posted_date, discovered_date, status,
                        eligibility_reason, salary_range, description,
                        source, raw_location, raw_work_mode, skip_reason
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    job.company,
                    job.title,
                    job.location,
                    job.work_mode.value if job.work_mode else None,
                    job.url,
                    job.posted_date.date() if job.posted_date else None,
                    job.discovered_date.date() if job.discovered_date else datetime.now().date(),
                    status,
                    eligibility_reason,
                    job.salary_range,
                    clean_description,
                    job.source,
                    job.raw_location,
                    job.raw_work_mode,
                    skip_reason
                ))
                
                saved_count += 1
                
            except sqlite3.IntegrityError:
                # Duplicate URL, skip
                pass
            except Exception as e:
                print(f"Error saving job {job.title} at {job.company}: {e}")
        
        conn.commit()
        conn.close()
        
        return saved_count
