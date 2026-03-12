#!/usr/bin/env python3
"""
One-time bulk cleanup: fix LinkedIn URLs in the jobs DB.

For each job with a linkedin.com URL:
  1. Calls Firecrawl to render the LinkedIn page and look for an "Apply" link
     pointing to a direct company ATS URL.
  2. If a company URL is found → PATCH /api/jobs/{id} to update job_url.
  3. If not found → marks link_verified=False via PATCH so the UI shows ❌ Dead.

Usage:
    python3 scripts/fix_linkedin_urls.py

Requires:
    - API running at http://localhost:8000
    - Firecrawl running at http://localhost:3002
"""

import re
import sqlite3
import sys
import requests

API_URL = "http://localhost:8000/api"
FIRECRAWL_URL = "http://localhost:3002"
DB_PATH = "database/job_tracker.db"

# Domains that indicate a real ATS / company careers URL
KNOWN_ATS_DOMAINS = [
    'greenhouse.io', 'lever.co', 'workday.com', 'myworkdayjobs.com',
    'bamboohr.com', 'smartrecruiters.com', 'ashbyhq.com', 'jobvite.com',
    'icims.com', 'taleo.net', 'successfactors.com', 'hire.trakstar.com',
    'recruitee.com', 'jazz.co', 'breezy.hr', 'pinpoint.com',
]

# Regex to pull http(s) URLs from markdown text
URL_RE = re.compile(r'https?://[^\s\)\]\"\'<>]+')


def get_linkedin_jobs(db_path: str) -> list[dict]:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, role, company, job_url FROM jobs WHERE job_url LIKE '%linkedin.com%' ORDER BY id"
    )
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows


def scrape_with_firecrawl(url: str) -> dict:
    """Call Firecrawl /v1/scrape. Returns data dict or empty dict on error."""
    try:
        resp = requests.post(
            f"{FIRECRAWL_URL}/v1/scrape",
            json={"url": url, "formats": ["markdown"], "waitFor": 3000},
            timeout=45,
        )
        if resp.ok:
            return resp.json().get("data", {})
    except Exception as e:
        print(f"  Firecrawl error: {e}")
    return {}


def extract_company_url(markdown: str) -> str | None:
    """
    Scan markdown for an Apply link pointing to a direct ATS / company URL.
    Returns the first match, or None.
    """
    urls = URL_RE.findall(markdown)
    for url in urls:
        url = url.rstrip('.,)')
        if 'linkedin.com' in url or 'indeed.com' in url:
            continue
        if any(d in url for d in KNOWN_ATS_DOMAINS):
            return url
        # Also catch /apply or /jobs/ paths on non-linkedin domains
        if re.search(r'/apply|/job/|/jobs/|/careers/', url, re.IGNORECASE):
            if 'linkedin' not in url and 'indeed' not in url:
                return url
    return None


def patch_job_url(job_id: int, new_url: str) -> bool:
    try:
        resp = requests.patch(
            f"{API_URL}/jobs/{job_id}",
            json={"job_url": new_url},
            timeout=10,
        )
        return resp.ok
    except Exception as e:
        print(f"  PATCH error: {e}")
        return False


def mark_link_dead(job_id: int) -> bool:
    """Mark link_verified=False by calling the verify-link endpoint indirectly via PATCH."""
    try:
        resp = requests.patch(
            f"{API_URL}/jobs/{job_id}",
            json={"link_verified": False},
            timeout=10,
        )
        return resp.ok
    except Exception as e:
        print(f"  PATCH (mark dead) error: {e}")
        return False


def main():
    print("=== LinkedIn URL Cleanup ===\n")

    jobs = get_linkedin_jobs(DB_PATH)
    if not jobs:
        print("No LinkedIn URLs found in DB. Nothing to do.")
        sys.exit(0)

    print(f"Found {len(jobs)} jobs with LinkedIn URLs.\n")
    fixed = 0
    dead = 0
    skipped = 0

    for job in jobs:
        jid = job['id']
        print(f"[{jid}] {job['company']} — {job['role']}")
        print(f"      URL: {job['job_url']}")

        data = scrape_with_firecrawl(job['job_url'])
        if not data:
            print("      → Firecrawl returned nothing. Skipping.")
            skipped += 1
            continue

        markdown = data.get("markdown", "") or ""
        final_url = (data.get("metadata", {}).get("url", "") or "").lower()

        # Auth wall check
        if 'linkedin.com/login' in final_url or 'linkedin.com/authwall' in final_url:
            print("      → Auth wall hit. Cannot resolve. Marking dead.")
            mark_link_dead(jid)
            dead += 1
            continue

        company_url = extract_company_url(markdown)
        if company_url:
            print(f"      → Found company URL: {company_url}")
            ok = patch_job_url(jid, company_url)
            if ok:
                print("      ✅ Updated job_url in DB.")
                fixed += 1
            else:
                print("      ⚠️  PATCH failed.")
                skipped += 1
        else:
            print("      → No direct ATS URL found. Marking dead.")
            mark_link_dead(jid)
            dead += 1

        print()

    print("=== Summary ===")
    print(f"  Fixed (URL updated):  {fixed}")
    print(f"  Marked dead:          {dead}")
    print(f"  Skipped (errors):     {skipped}")
    print(f"  Total processed:      {len(jobs)}")


if __name__ == "__main__":
    main()
