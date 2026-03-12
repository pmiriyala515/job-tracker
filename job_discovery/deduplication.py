"""
Deduplication System

Prevents duplicate job listings using multiple strategies:
1. Exact URL matching
2. Fuzzy company + role matching
3. Description similarity
"""

from typing import List, Optional
import Levenshtein
from job_discovery.sources.base import Job


class JobDeduplicator:
    """
    Deduplicates job listings using multiple strategies.
    """
    
    # Thresholds
    FUZZY_MATCH_THRESHOLD = 0.85  # 85% similarity for company+role
    DESCRIPTION_SIMILARITY_THRESHOLD = 0.90  # 90% similarity for descriptions
    
    def __init__(self, existing_jobs: List[Job]):
        """
        Initialize with existing jobs from database.
        
        Args:
            existing_jobs: List of jobs already in the database
        """
        self.existing_jobs = existing_jobs
        self._url_index = {job.url: job for job in existing_jobs}
        self._company_role_index = self._build_company_role_index(existing_jobs)
    
    def _build_company_role_index(self, jobs: List[Job]) -> dict:
        """Build index of normalized company+role strings"""
        index = {}
        for job in jobs:
            key = self._normalize_company_role(job.company, job.title)
            if key not in index:
                index[key] = []
            index[key].append(job)
        return index
    
    def _normalize_company_role(self, company: str, role: str) -> str:
        """Normalize company and role for comparison"""
        return f"{company.lower().strip()}|{role.lower().strip()}"
    
    def find_duplicate(self, job: Job) -> Optional[Job]:
        """
        Find if this job is a duplicate of an existing job.
        
        Args:
            job: Job to check for duplicates
            
        Returns:
            The existing job if duplicate found, None otherwise
        """
        # Strategy 1: Exact URL match
        if job.url in self._url_index:
            return self._url_index[job.url]
        
        # Strategy 2: Fuzzy company + role match
        fuzzy_match = self._find_fuzzy_match(job)
        if fuzzy_match:
            return fuzzy_match
        
        # Strategy 3: Description similarity (expensive, only if needed)
        # Skip for now - can add later if needed
        
        return None
    
    def _find_fuzzy_match(self, job: Job) -> Optional[Job]:
        """Find fuzzy match based on company and role similarity"""
        job_key = self._normalize_company_role(job.company, job.title)
        
        # Check exact normalized match first
        if job_key in self._company_role_index:
            # Multiple jobs with same company+role, check if any match
            for existing_job in self._company_role_index[job_key]:
                if self._is_similar_job(job, existing_job):
                    return existing_job
        
        # Check fuzzy matches across all existing jobs
        for existing_job in self.existing_jobs:
            if self._is_fuzzy_match(job, existing_job):
                return existing_job
        
        return None
    
    def _is_fuzzy_match(self, job1: Job, job2: Job) -> bool:
        """Check if two jobs are fuzzy matches"""
        # Calculate similarity for company
        company_similarity = Levenshtein.ratio(
            job1.company.lower(), 
            job2.company.lower()
        )
        
        # Calculate similarity for role
        role_similarity = Levenshtein.ratio(
            job1.title.lower(),
            job2.title.lower()
        )
        
        # Both must be above threshold
        return (company_similarity >= self.FUZZY_MATCH_THRESHOLD and 
                role_similarity >= self.FUZZY_MATCH_THRESHOLD)
    
    def _is_similar_job(self, job1: Job, job2: Job) -> bool:
        """Check if two jobs are similar (for exact normalized matches)"""
        # If company and role are exactly the same (normalized), 
        # check if descriptions are very similar
        if len(job1.description) > 100 and len(job2.description) > 100:
            desc_similarity = Levenshtein.ratio(
                job1.description[:500].lower(),
                job2.description[:500].lower()
            )
            return desc_similarity >= self.DESCRIPTION_SIMILARITY_THRESHOLD
        return True  # If descriptions are short, assume same job
    
    def is_duplicate(self, job: Job) -> bool:
        """
        Check if job is a duplicate.
        
        Args:
            job: Job to check
            
        Returns:
            True if duplicate, False otherwise
        """
        return self.find_duplicate(job) is not None
    
    def filter_duplicates(self, jobs: List[Job]) -> List[Job]:
        """
        Filter out duplicate jobs from a list.
        
        Args:
            jobs: List of jobs to filter
            
        Returns:
            List of non-duplicate jobs
        """
        unique_jobs = []
        for job in jobs:
            if not self.is_duplicate(job):
                unique_jobs.append(job)
                # Add to indices for subsequent checks in this batch
                self._url_index[job.url] = job
                key = self._normalize_company_role(job.company, job.title)
                if key not in self._company_role_index:
                    self._company_role_index[key] = []
                self._company_role_index[key].append(job)
        
        return unique_jobs
