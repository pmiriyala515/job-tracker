"""
Job Discovery CLI

Command-line interface for testing job discovery system.
"""

import asyncio
import sys
from job_discovery.sources.remotive import RemotiveSource
from job_discovery.filters.eligibility import EligibilityFilter
from job_discovery.filters.role_matcher import RoleMatcher
from job_discovery.deduplication import JobDeduplicator


async def test_discovery():
    """Test job discovery from Remotive"""
    print("=" * 80)
    print("JOB DISCOVERY TEST - Remotive API")
    print("=" * 80)
    print()
    
    # Initialize components
    print("Initializing components...")
    remotive = RemotiveSource()
    eligibility_filter = EligibilityFilter()
    role_matcher = RoleMatcher()
    deduplicator = JobDeduplicator(existing_jobs=[])  # Empty for test
    
    # Fetch jobs
    print(f"Fetching jobs from {remotive.name}...")
    jobs = await remotive.fetch_jobs(limit=100)
    print(f"✓ Fetched {len(jobs)} jobs\n")
    
    # Filter by role
    print("Filtering by target roles...")
    role_matched_jobs = [job for job in jobs if role_matcher.matches_target_role(job.title)]
    print(f"✓ {len(role_matched_jobs)} jobs match target roles\n")
    
    # Apply eligibility filter
    print("Applying eligibility filter (AGENTS.md rules)...")
    eligible_jobs = []
    skipped_jobs = []
    
    for job in role_matched_jobs:
        filtered_job = eligibility_filter.filter_job(job)
        if filtered_job.eligibility_status.value == "eligible":
            eligible_jobs.append(filtered_job)
        else:
            skipped_jobs.append(filtered_job)
    
    print(f"✓ {len(eligible_jobs)} eligible jobs")
    print(f"✓ {len(skipped_jobs)} skipped jobs\n")
    
    # Display results
    print("=" * 80)
    print("ELIGIBLE JOBS")
    print("=" * 80)
    for i, job in enumerate(eligible_jobs[:5], 1):  # Show first 5
        print(f"\n{i}. {job.title}")
        print(f"   Company: {job.company}")
        print(f"   Location: {job.location}")
        print(f"   Work Mode: {job.work_mode.value}")
        print(f"   URL: {job.url[:60]}...")
    
    if len(eligible_jobs) > 5:
        print(f"\n... and {len(eligible_jobs) - 5} more eligible jobs")
    
    print("\n" + "=" * 80)
    print("SKIPPED JOBS (Sample)")
    print("=" * 80)
    for i, job in enumerate(skipped_jobs[:3], 1):  # Show first 3
        print(f"\n{i}. {job.title}")
        print(f"   Company: {job.company}")
        print(f"   Reason: {job.skip_reason}")
    
    if len(skipped_jobs) > 3:
        print(f"\n... and {len(skipped_jobs) - 3} more skipped jobs")
    
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print(f"Total fetched: {len(jobs)}")
    print(f"Role matched: {len(role_matched_jobs)}")
    print(f"Eligible: {len(eligible_jobs)}")
    print(f"Skipped: {len(skipped_jobs)}")
    print()


if __name__ == "__main__":
    asyncio.run(test_discovery())
