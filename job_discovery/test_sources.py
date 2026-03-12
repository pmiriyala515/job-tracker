"""
Test Job Discovery with All Sources

Tests Remotive, Adzuna (if configured), and Greenhouse scraper.
"""

import asyncio
from job_discovery.service import DiscoveryService


async def test_all_sources():
    """Test job discovery from all sources"""
    print("=" * 80)
    print("JOB DISCOVERY TEST - ALL SOURCES")
    print("=" * 80)
    print()
    
    # Initialize service
    service = DiscoveryService("database/job_tracker.db")
    
    print(f"Configured sources: {list(service.sources.keys())}")
    print()
    
    # Run discovery
    print("Running discovery...")
    results = await service.discover_jobs(sources=None, limit_per_source=10)
    
    # Display results
    print("\n" + "=" * 80)
    print("DISCOVERY RESULTS")
    print("=" * 80)
    print(f"Total fetched: {results['total_fetched']}")
    print(f"Role matched: {results['role_matched']}")
    print(f"Eligible: {results['eligible']}")
    print(f"Skipped: {results['skipped']}")
    print(f"Duplicates: {results['duplicates']}")
    print(f"Saved to database: {results['saved']}")
    print()
    
    print("Per-source breakdown:")
    for source, count in results['sources'].items():
        print(f"  {source}: {count} jobs")
    print()


if __name__ == "__main__":
    asyncio.run(test_all_sources())
