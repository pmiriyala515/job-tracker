"""
Role Matcher - Filters jobs by target roles

Matches jobs against target roles: DevOps Engineer, SRE, Platform Engineer, Cloud Engineer
Includes variations: Senior, Staff, Lead, Principal
Excludes: Manager (unless requested), Intern, Junior (unless requested)
"""

import re
from typing import List


class RoleMatcher:
    """Matches job titles against target roles"""
    
    # Target roles (base)
    TARGET_ROLES = [
        "devops engineer",
        "site reliability engineer",
        "sre",
        "platform engineer",
        "cloud engineer",
        "infrastructure engineer",
    ]
    
    # Acceptable seniority levels
    SENIORITY_LEVELS = [
        "",  # No prefix
        "senior",
        "sr",
        "staff",
        "lead",
        "principal",
    ]
    
    # Excluded keywords
    EXCLUDED_KEYWORDS = [
        "manager",
        "intern",
        "junior",
        "jr",
        "entry level",
    ]
    
    def __init__(self, include_manager: bool = False, include_junior: bool = False):
        """
        Initialize role matcher.
        
        Args:
            include_manager: If True, include manager roles
            include_junior: If True, include junior/intern roles
        """
        self.include_manager = include_manager
        self.include_junior = include_junior
    
    def matches_target_role(self, title: str) -> bool:
        """
        Check if job title matches target roles.
        
        Args:
            title: Job title to check
            
        Returns:
            True if matches, False otherwise
        """
        title_lower = title.lower().strip()
        
        # Check for excluded keywords first
        if not self.include_manager and "manager" in title_lower:
            return False
        
        if not self.include_junior:
            for keyword in ["intern", "junior", "jr", "entry level"]:
                if keyword in title_lower:
                    return False
        
        # Check if title contains any target role
        for role in self.TARGET_ROLES:
            if role in title_lower:
                return True
        
        # Check for common variations (expanded)
        keywords = [
            "devops", "devsecops", "dev sec ops", "sre", "reliability",
            "systems engineer", "automation engineer",
            "kubernetes", "k8s",
            "aws engineer", "azure engineer", "gcp engineer",
            "release engineer", "build engineer",
            "observability",        # catches "Grafana Cloud Observability, Kubernetes Monitoring"
            "mlops",
            "ml platform",
            "production engineer",
            "cloud infrastructure",
        ]
        if any(keyword in title_lower for keyword in keywords):
            return True
        
        return False
    
    def get_role_category(self, title: str) -> str:
        """
        Categorize the role.
        
        Args:
            title: Job title
            
        Returns:
            Role category (e.g., "DevOps Engineer", "SRE", etc.)
        """
        title_lower = title.lower()
        
        if "site reliability" in title_lower or title_lower == "sre":
            return "Site Reliability Engineer"
        elif "devops" in title_lower:
            return "DevOps Engineer"
        elif "platform" in title_lower:
            return "Platform Engineer"
        elif "cloud" in title_lower:
            return "Cloud Engineer"
        elif "infrastructure" in title_lower:
            return "Infrastructure Engineer"
        else:
            return "Other"
