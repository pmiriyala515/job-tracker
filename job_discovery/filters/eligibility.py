"""
Eligibility Filter - Implements AGENTS.md Rules

This module implements the strict eligibility filtering rules defined in AGENTS.md
for remote, hybrid, and time zone requirements.
"""

import re
from typing import Tuple
from job_discovery.sources.base import Job, EligibilityStatus, WorkMode


class EligibilityFilter:
    """
    Filters jobs based on AGENTS.md eligibility rules.
    
    Rules implemented:
    1. Remote eligibility (US-only, state restrictions, geo-restrictions)
    2. Hybrid eligibility (Atlanta, Denver, Houston only)
    3. Time zone requirements (US time zones only)
    4. Onsite restrictions (5-days onsite = skip)
    """
    
    # Eligible cities for hybrid roles
    ELIGIBLE_CITIES = ["atlanta", "denver", "houston"]
    
    # Eligible states for state-restricted remote
    ELIGIBLE_STATES = ["GA", "CO", "TX", "NC", "VA", "georgia", "colorado", "texas", 
                       "north carolina", "virginia"]
    
    # Remote eligibility patterns
    REMOTE_ELIGIBLE_PATTERNS = [
        r"us\s+remote",
        r"remote\s+\(us\)",
        r"united\s+states\s+\(remote\)",
        r"remote[—\-]\s*united\s+states",
        r"remote\s+\(most\s+us\s+states\)",
        r"remote\s*[—\-]\s*us",
        r"remote\s+usa",
    ]
    
    # Time zone eligible patterns
    TZ_ELIGIBLE_PATTERNS = [
        r"us\s+time\s+zones?",
        r"americas",
        r"north\s+america",
        r"core\s+hours\s+et[—\-]pt",
        r"continental\s+us\s+hours",
        r"us\s+business\s+hours",
        r"working\s+hours\s+aligned\s+to\s+us",
        r"anytime\s+in\s+us",
    ]
    
    # Time zone ineligible patterns (hard reject)
    TZ_INELIGIBLE_PATTERNS = [
        r"emea\s+hours",
        r"apac\s+hours",
        r"japan\s+hours",
        r"overnight",
        r"night\s+shift",
        r"graveyard\s+shift",
    ]
    
    def is_eligible(self, job: Job) -> Tuple[bool, str]:
        """
        Check if a job is eligible based on AGENTS.md rules.
        
        Args:
            job: Job object to check
            
        Returns:
            Tuple of (is_eligible: bool, reason: str)
        """
        # Combine location and description for analysis
        text = f"{job.raw_location or job.location or ''} {job.raw_work_mode or ''} {job.description}".lower()
        
        # Check for hard reject time zone patterns first
        if self._has_ineligible_timezone(text):
            return False, "Time zone requirement (EMEA/APAC/night shift)"
        
        # Determine work mode
        work_mode = self._determine_work_mode(text, job)
        
        if work_mode == WorkMode.REMOTE:
            return self._check_remote_eligibility(text, job)
        elif work_mode == WorkMode.HYBRID:
            return self._check_hybrid_eligibility(text, job)
        elif work_mode == WorkMode.ONSITE:
            return False, "Onsite role (not eligible)"
        else:
            return False, "Work mode unclear or outside scope"
    
    def _has_ineligible_timezone(self, text: str) -> bool:
        """Check for hard reject time zone patterns"""
        for pattern in self.TZ_INELIGIBLE_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        return False
    
    def _determine_work_mode(self, text: str, job: Job) -> WorkMode:
        """Determine the work mode from job text"""
        # PRIORITY 1: If job.work_mode is explicitly set by the source, trust it
        if job.work_mode and job.work_mode != WorkMode.UNKNOWN:
            return job.work_mode
        
        # PRIORITY 2: Check for strong remote indicators
        # These patterns indicate a truly remote position
        if any(re.search(pattern, text, re.IGNORECASE) for pattern in self.REMOTE_ELIGIBLE_PATTERNS):
            return WorkMode.REMOTE
        
        # Also check for explicit "remote" in location or work_mode fields
        location_text = f"{job.raw_location or job.location or ''} {job.raw_work_mode or ''}".lower()
        if re.search(r'\b(remote|work from (home|anywhere)|fully remote|100% remote)\b', location_text, re.IGNORECASE):
            return WorkMode.REMOTE
        
        # PRIORITY 3: Check for hybrid indicators (must be explicit, not just mentioning the word)
        # Only classify as hybrid if there are clear hybrid work patterns
        if re.search(r'\b(hybrid work|hybrid role|hybrid position|hybrid schedule|days? (in|at) office)\b', text, re.IGNORECASE):
            return WorkMode.HYBRID
        
        # PRIORITY 4: Check for onsite indicators
        if re.search(r'\b(on[- ]?site|in[- ]?office|office[- ]?based)\b', text, re.IGNORECASE):
            return WorkMode.ONSITE
        
        return WorkMode.UNKNOWN

    
    def _check_remote_eligibility(self, text: str, job: Job) -> Tuple[bool, str]:
        """
        Check remote job eligibility.
        
        Rules:
        - Must be US remote
        - If state-restricted, must include GA, CO, TX, NC, or VA
        - If geo-restricted (within X miles), must be Atlanta, Denver, or Houston
        - If "Remote | Global", must explicitly mention US time zones
        """
        # Check for "Remote | Global" without US time zone mention
        if re.search(r"remote\s*\|\s*global", text, re.IGNORECASE):
            if not any(re.search(pattern, text, re.IGNORECASE) for pattern in self.TZ_ELIGIBLE_PATTERNS):
                return False, "Remote Global without explicit US time zones"
        
        # Check for geo-restriction (within X miles of city)
        geo_match = re.search(r"within\s+(\d+)\s+miles?\s+of\s+([a-z\s]+)", text, re.IGNORECASE)
        if geo_match:
            city = geo_match.group(2).strip().lower()
            if not any(eligible_city in city for eligible_city in self.ELIGIBLE_CITIES):
                return False, f"Remote geo-restricted to {city} (not eligible city)"
        
        # Check for state restrictions
        state_match = re.search(r"remote\s+\(([a-z,\s]+)\)", text, re.IGNORECASE)
        if state_match:
            states = state_match.group(1).upper().split(",")
            states = [s.strip() for s in states]
            if not any(state in self.ELIGIBLE_STATES or state.lower() in [s.lower() for s in self.ELIGIBLE_STATES] for state in states):
                return False, f"Remote state-restricted ({', '.join(states[:3])}...) - no eligible states"
        
        # Check for explicit US remote patterns
        if any(re.search(pattern, text, re.IGNORECASE) for pattern in self.REMOTE_ELIGIBLE_PATTERNS):
            return True, "Eligible - US Remote"
        
        # If we get here and it says "remote" but no clear US indication
        if re.search(r"\bremote\b", text, re.IGNORECASE):
            # Check for US time zone mentions as backup
            if any(re.search(pattern, text, re.IGNORECASE) for pattern in self.TZ_ELIGIBLE_PATTERNS):
                return True, "Eligible - Remote with US time zones"
            else:
                # UNCLEAR ELIGIBILITY - Allow manual review instead of auto-skip
                return True, "⚠️ Remote but unclear if US-eligible"
        
        # UNCLEAR ELIGIBILITY - Allow manual review
        return True, "⚠️ Remote eligibility unclear"
    
    def _check_hybrid_eligibility(self, text: str, job: Job) -> Tuple[bool, str]:
        """
        Check hybrid job eligibility.
        
        Rules:
        - Must be in Atlanta, Denver, or Houston metro
        - Must not be 5-days onsite
        """
        # Check for 5-days onsite
        if re.search(r"5[- ]?days?[- ]?(onsite|in[- ]?office)", text, re.IGNORECASE):
            return False, "Hybrid but 5-days onsite"
        
        # Check if location mentions eligible city
        location_text = f"{job.raw_location or job.location or ''}".lower()
        for city in self.ELIGIBLE_CITIES:
            if city in location_text:
                return True, f"Eligible - Hybrid in {city.title()}"
        
        # If no eligible city found
        return False, "Hybrid but not in eligible city (Atlanta, Denver, Houston)"
    
    def filter_job(self, job: Job) -> Job:
        """
        Apply eligibility filter to a job and update its status.
        
        Args:
            job: Job object to filter
            
        Returns:
            Job object with updated eligibility_status and skip_reason
        """
        is_eligible, reason = self.is_eligible(job)
        
        if is_eligible:
            job.eligibility_status = EligibilityStatus.ELIGIBLE
            job.skip_reason = None
        else:
            job.eligibility_status = EligibilityStatus.SKIPPED
            job.skip_reason = reason
        
        return job
