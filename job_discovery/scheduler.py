"""
Automated Job Discovery Scheduler

Uses APScheduler to run job discovery on a schedule.
"""

import asyncio
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime
from job_discovery import config
from job_discovery.service import DiscoveryService


class DiscoveryScheduler:
    """Manages automated job discovery scheduling"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.discovery_service = DiscoveryService(db_path)
        self.scheduler = BackgroundScheduler()
        self.last_run = None
        self.last_results = None
    
    def start(self):
        """Start the scheduler"""
        if not config.AUTO_DISCOVERY_ENABLED:
            print("Automated discovery is disabled. Set AUTO_DISCOVERY_ENABLED=true to enable.")
            return
        
        # Parse cron schedule
        trigger = CronTrigger.from_crontab(config.DISCOVERY_SCHEDULE_CRON)
        
        # Add job to scheduler
        self.scheduler.add_job(
            self._run_discovery,
            trigger=trigger,
            id="job_discovery",
            name="Automated Job Discovery",
            replace_existing=True
        )
        
        self.scheduler.start()
        print(f"✓ Scheduler started. Discovery will run: {config.DISCOVERY_SCHEDULE_CRON}")
        print(f"  Next run: {self.scheduler.get_job('job_discovery').next_run_time}")
    
    def stop(self):
        """Stop the scheduler"""
        self.scheduler.shutdown()
        print("✓ Scheduler stopped")
    
    def _run_discovery(self):
        """Run discovery job (called by scheduler)"""
        print(f"\n{'='*80}")
        print(f"AUTOMATED JOB DISCOVERY - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*80}\n")
        
        try:
            # Run discovery asynchronously
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            results = loop.run_until_complete(
                self.discovery_service.discover_jobs(
                    sources=None,  # Use all enabled sources
                    limit_per_source=config.MAX_JOBS_PER_SOURCE
                )
            )
            
            loop.close()
            
            # Store results
            self.last_run = datetime.now()
            self.last_results = results
            
            # Print summary
            print(f"\n✓ Discovery completed:")
            print(f"  Total fetched: {results['total_fetched']}")
            print(f"  Role matched: {results['role_matched']}")
            print(f"  Eligible: {results['eligible']}")
            print(f"  Skipped: {results['skipped']}")
            print(f"  Saved: {results['saved']}")
            print(f"\n{'='*80}\n")
            
        except Exception as e:
            print(f"✗ Discovery failed: {e}")
    
    def run_now(self):
        """Manually trigger discovery immediately"""
        print("Running discovery manually...")
        self._run_discovery()
    
    def get_status(self) -> dict:
        """Get scheduler status"""
        job = self.scheduler.get_job("job_discovery")
        
        return {
            "enabled": config.AUTO_DISCOVERY_ENABLED,
            "schedule": config.DISCOVERY_SCHEDULE_CRON,
            "next_run": job.next_run_time.isoformat() if job and job.next_run_time else None,
            "last_run": self.last_run.isoformat() if self.last_run else None,
            "last_results": self.last_results
        }


# Global scheduler instance
_scheduler = None

def get_scheduler(db_path: str) -> DiscoveryScheduler:
    """Get or create global scheduler instance"""
    global _scheduler
    if _scheduler is None:
        _scheduler = DiscoveryScheduler(db_path)
    return _scheduler
