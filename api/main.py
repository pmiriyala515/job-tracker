#!/usr/bin/env python3
"""
FastAPI backend for Job Application Portal.

Provides REST API for:
- Job listings
- Application management
- File downloads
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, date
import sqlite3
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

app = FastAPI(title="Job Application Portal API")

# CORS middleware for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173", 
        "http://localhost:5174", 
        "http://localhost:5175", 
        "http://localhost:3000",
        "http://192.168.1.154:5173"  # Local network access
    ],  # Vite ports
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database path
# DB_PATH = "database/job_tracker.db"
DB_PATH = os.getenv("DB_PATH", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "database", "job_tracker.db"))

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLICATIONS_BASE = os.path.join(REPO_ROOT, "applications")

HUMANIZATION_RULES = """
HUMANIZATION RULES (non-negotiable — violating these will produce an unusable resume):

NEVER use these AI-signal words/phrases:
- Verbs: Leverage, Delve, Spearhead, Facilitate, Underscore, Revolutionize, Pivoted, Reimagined, Utilize
- Adjectives/Nouns: Synergy, Comprehensive, Multifaceted, Cutting-edge, Paradigm, Landscape, Myriad, Plethora, Dynamic
- Filler phrases: "Demonstrated ability to...", "Proven expertise in...", "At its core...", "In the realm of..."

USE instead:
- Simple strong verbs: "Used" not "Utilized", "Led" not "Facilitated", "Built" not "Spearheaded"
- Concrete numbers: "Reduced deployment time by 40%" not "Improved efficiency"
- Specific tools/outcomes: "Migrated 12 microservices to EKS" not "Managed cloud infrastructure"

STRUCTURAL rules:
- Vary bullet length — mix short punchy bullets with longer context-rich ones (not all the same rhythm)
- Vary bullet structure — not every bullet starts with "Verb + Object + Result"
- Use em-dashes (—) at most once per section; prefer commas or periods
- NEVER leave placeholder text like [Company Name], [Year], [X%] — always use real values or omit
"""

# Pydantic models
class Job(BaseModel):
    id: Optional[int] = None
    company: str
    role: str
    location: Optional[str] = None
    work_mode: Optional[str] = "remote"
    job_url: Optional[str] = None
    posted_date: Optional[date] = None
    discovered_date: Optional[date] = None
    status: str = "new_listing"
    eligibility_reason: Optional[str] = None
    salary_range: Optional[str] = None
    notes: Optional[str] = None
    rejection_reason: Optional[str] = None
    interested: Optional[bool] = None
    link_verified: Optional[bool] = None
    link_last_checked: Optional[datetime] = None
    response_date: Optional[date] = None
    interview_date: Optional[date] = None

class SkipReason(BaseModel):
    id: Optional[int] = None
    reason_text: str
    is_default: bool = False

class Application(BaseModel):
    id: Optional[int] = None
    job_id: int
    folder_path: Optional[str] = None
    resume_md_path: Optional[str] = None
    cover_letter_md_path: Optional[str] = None
    resume_docx_path: Optional[str] = None
    cover_letter_docx_path: Optional[str] = None
    applied_date: Optional[date] = None
    status: str = "draft"
    notes: Optional[str] = None

class ManualJobInput(BaseModel):
    """Model for manually adding jobs"""
    company: str
    role: str
    job_url: str
    location: Optional[str] = None
    work_mode: Optional[str] = "remote"
    salary_range: Optional[str] = None
    description: Optional[str] = None

class ProcessRequest(BaseModel):
    provider: Optional[str] = None
    model:    Optional[str] = None

# Database helper
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def get_setting(key: str, default: str = None) -> str:
    conn = get_db()
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    conn.close()
    return row["value"] if row else default

def set_setting(key: str, value: str):
    conn = get_db()
    conn.execute(
        "INSERT INTO settings (key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=CURRENT_TIMESTAMP",
        (key, value)
    )
    conn.commit()
    conn.close()

# API Endpoints

@app.get("/")
async def root():
    return {"message": "Job Application Portal API", "version": "1.0.0"}

@app.get("/api/jobs", response_model=List[dict])
async def get_jobs(status: Optional[str] = None):
    """Get all jobs, optionally filtered by status."""
    conn = get_db()
    cursor = conn.cursor()
    
    if status:
        cursor.execute("SELECT * FROM jobs WHERE status = ? ORDER BY discovered_date DESC", (status,))
    else:
        cursor.execute("SELECT * FROM jobs ORDER BY discovered_date DESC")
    
    jobs = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return jobs

@app.get("/api/jobs/listings")
async def get_job_listings():
    """Get jobs for Job Listings tab (new_listing, interested, ready_to_apply, generating, skipped)."""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT * FROM jobs 
        WHERE status IN ('new_listing', 'interested', 'generating', 'ready_to_apply', 'skipped')
        ORDER BY 
            CASE status
                WHEN 'new_listing' THEN 1
                WHEN 'interested' THEN 2
                WHEN 'generating' THEN 3
                WHEN 'ready_to_apply' THEN 4
                WHEN 'skipped' THEN 5
            END,
            discovered_date DESC
    """)
    
    jobs = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return jobs

@app.get("/api/jobs/applications")
async def get_job_applications():
    """Get jobs for Applications tab (applied and beyond)."""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT * FROM jobs 
        WHERE status IN ('applied', 'not_responded', 'responded_rejected', 
                        'interview_phone_screen', 'interview_technical', 
                        'interview_onsite', 'interview_rejected', 'offer', 'ghosted')
        ORDER BY discovered_date DESC
    """)
    
    jobs = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return jobs

@app.get("/api/jobs/discovered")
async def get_discovered_jobs(limit: int = 100):
    """Get newly discovered jobs (not yet reviewed)."""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT * FROM jobs 
        WHERE status IN ('new_listing', 'skipped') 
        AND source IS NOT NULL
        ORDER BY discovered_date DESC, id DESC
        LIMIT ?
    """, (limit,))
    
    jobs = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return jobs

@app.get("/api/jobs/{job_id}")
async def get_job(job_id: int):
    """Get single job details."""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
    job = cursor.fetchone()
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    # Get associated application if exists
    cursor.execute("SELECT * FROM applications WHERE job_id = ?", (job_id,))
    application = cursor.fetchone()
    
    conn.close()
    
    result = dict(job)
    result['application'] = dict(application) if application else None
    
    return result

@app.post("/api/jobs")
async def create_job(job: Job):
    """Create a new job entry."""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT INTO jobs (company, role, location, work_mode, job_url, posted_date, status, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (job.company, job.role, job.location, job.work_mode, job.job_url, 
          job.posted_date, job.status, job.notes))
    
    job_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    return {"id": job_id, "message": "Job created successfully"}

@app.patch("/api/jobs/{job_id}")
async def update_job(job_id: int, updates: dict):
    """Update job fields (status, rejection_reason, etc.)."""
    conn = get_db()
    cursor = conn.cursor()
    
    # Check if job exists
    cursor.execute("SELECT id FROM jobs WHERE id = ?", (job_id,))
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail="Job not found")
    
    # Build dynamic UPDATE query based on provided fields
    allowed_fields = ['status', 'rejection_reason', 'notes', 'location', 'work_mode', 'salary_range',
                     'interested', 'link_verified', 'link_last_checked', 'response_date', 'interview_date',
                     'company', 'role', 'job_url', 'description']
    update_fields = []
    values = []
    
    for field, value in updates.items():
        if field in allowed_fields:
            update_fields.append(f"{field} = ?")
            values.append(value)
    
    if not update_fields:
        conn.close()
        raise HTTPException(status_code=400, detail="No valid fields to update")
    
    values.append(job_id)
    query = f"UPDATE jobs SET {', '.join(update_fields)} WHERE id = ?"
    
    cursor.execute(query, values)
    conn.commit()
    conn.close()
    
    return {"message": "Job updated successfully"}

@app.put("/api/jobs/{job_id}/status")
async def update_job_status(job_id: int, status: str):
    """Update job status."""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("UPDATE jobs SET status = ? WHERE id = ?", (status, job_id))
    conn.commit()
    conn.close()
    
    return {"message": "Status updated successfully"}

@app.post("/api/jobs/{job_id}/interested")
async def mark_job_interested(job_id: int):
    """Mark job as interested (moves from Discovery to Job Listings)."""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("UPDATE jobs SET status = 'interested' WHERE id = ?", (job_id,))
    conn.commit()
    conn.close()
    
    return {"message": "Job marked as interested", "job_id": job_id}

@app.get("/api/jobs/interested")
async def get_interested_jobs():
    """Get all jobs marked as interested (for Job Listings tab)."""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT * FROM jobs 
        WHERE status = 'interested'
        ORDER BY discovered_date DESC, id DESC
    """)
    
    jobs = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return jobs


@app.post("/api/discovery/refresh")
async def refresh_discovery():
    """Trigger job discovery and return results."""
    try:
        # Import discovery service
        import sys
        import os
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from job_discovery.service import DiscoveryService
        
        # Run discovery
        service = DiscoveryService(DB_PATH)
        results = await service.discover_jobs()
        
        return {
            "success": True,
            "message": "Discovery completed",
            "results": {
                "total_fetched": results.get("total_fetched", 0),
                "role_matched": results.get("role_matched", 0),
                "eligible": results.get("eligible", 0),
                "skipped": results.get("skipped", 0),
                "saved": results.get("saved", 0),
                "duplicates": results.get("duplicates", 0)
            }
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"Discovery failed: {str(e)}",
            "results": None
        }


@app.post("/api/jobs/manual")
async def add_manual_job(job: ManualJobInput):
    """Add a job manually found by the user."""
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT INTO jobs (
                company, role, location, work_mode, job_url,
                salary_range, description, status, source, discovered_date
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'interested', 'manual', ?)
        """, (
            job.company,
            job.role,
            job.location,
            job.work_mode,
            job.job_url,
            job.salary_range,
            job.description,
            date.today()
        ))
        
        job_id = cursor.lastrowid

        # Build folder name per AGENTS.md convention
        today = date.today().isoformat()
        folder_name = f"{today}-{job.company.replace(' ', '-')}-{job.role.replace(' ', '-')}"
        folder_abs = os.path.join(APPLICATIONS_BASE, folder_name)
        folder_rel = os.path.join("applications", folder_name)

        # Create directory scaffold
        os.makedirs(os.path.join(folder_abs, "INTERVIEW_PREP"), exist_ok=True)

        # Write JOB_DESCRIPTION.md
        jd_content = f"# {job.role} — {job.company}\n\n**URL:** {job.job_url}\n\n"
        if job.description:
            jd_content += job.description
        jd_abs = os.path.join(folder_abs, "JOB_DESCRIPTION.md")
        with open(jd_abs, "w") as f:
            f.write(jd_content)

        # Write INTERVIEW_PREP/prep.md stub
        prep_abs = os.path.join(folder_abs, "INTERVIEW_PREP", "prep.md")
        with open(prep_abs, "w") as f:
            f.write(f"# Interview Prep — {job.role} at {job.company}\n\n## Questions\n\n## Notes\n")

        # Insert applications record
        jd_rel = os.path.join(folder_rel, "JOB_DESCRIPTION.md")
        cursor.execute("""
            INSERT INTO applications (job_id, folder_path, job_description_path, status)
            VALUES (?, ?, ?, 'draft')
        """, (job_id, folder_rel, jd_rel))

        conn.commit()

        return {
            "success": True,
            "message": "Job added successfully",
            "job_id": job_id,
            "folder_path": folder_rel
        }
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to add job: {str(e)}")
    finally:
        conn.close()


@app.get("/api/applications")
async def get_applications():
    """Get all applications with job details."""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT 
            a.*,
            j.company,
            j.role,
            j.location,
            j.work_mode,
            j.job_url
        FROM applications a
        JOIN jobs j ON a.job_id = j.id
        ORDER BY a.created_at DESC
    """)
    
    applications = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return applications

@app.get("/api/applications/{app_id}")
async def get_application(app_id: int):
    """Get single application details."""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT 
            a.*,
            j.company,
            j.role,
            j.location,
            j.work_mode,
            j.job_url,
            j.posted_date
        FROM applications a
        JOIN jobs j ON a.job_id = j.id
        WHERE a.id = ?
    """, (app_id,))
    
    application = cursor.fetchone()
    conn.close()
    
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    return dict(application)

@app.get("/api/stats")
async def get_stats():
    """Get dashboard statistics."""
    conn = get_db()
    cursor = conn.cursor()
    
    # Total jobs
    cursor.execute("SELECT COUNT(*) as total FROM jobs")
    total_jobs = cursor.fetchone()['total']
    
    # Total applications
    cursor.execute("SELECT COUNT(*) as total FROM applications")
    total_applications = cursor.fetchone()['total']
    
    # Status breakdown
    cursor.execute("SELECT status, COUNT(*) as count FROM jobs GROUP BY status")
    status_breakdown = {row['status']: row['count'] for row in cursor.fetchall()}
    
    # Recent activity (last 7 days)
    cursor.execute("""
        SELECT COUNT(*) as count FROM jobs 
        WHERE discovered_date >= date('now', '-7 days')
    """)
    recent_jobs = cursor.fetchone()['count']
    
    conn.close()
    
    return {
        "total_jobs": total_jobs,
        "total_applications": total_applications,
        "status_breakdown": status_breakdown,
        "recent_jobs_7d": recent_jobs
    }

# New endpoints for Phase 2.4

@app.get("/api/skip-reasons")
async def get_skip_reasons():
    """Get all skip reasons (default + custom)."""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM skip_reasons ORDER BY is_default DESC, reason_text ASC")
    reasons = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return reasons

@app.post("/api/skip-reasons")
async def create_skip_reason(reason: SkipReason):
    """Create a new custom skip reason."""
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT INTO skip_reasons (reason_text, is_default)
            VALUES (?, 0)
        """, (reason.reason_text,))
        
        reason_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return {"id": reason_id, "message": "Skip reason created successfully"}
    except sqlite3.IntegrityError:
        conn.close()
        raise HTTPException(status_code=400, detail="Skip reason already exists")

@app.post("/api/jobs/{job_id}/skip")
async def skip_job(job_id: int, reason_ids: List[int]):
    """Mark job as skipped with selected reasons."""
    conn = get_db()
    cursor = conn.cursor()
    
    # Update job status
    cursor.execute("""
        UPDATE jobs 
        SET status = 'skipped', interested = 0 
        WHERE id = ?
    """, (job_id,))
    
    # Clear existing reasons
    cursor.execute("DELETE FROM job_skip_reasons WHERE job_id = ?", (job_id,))
    
    # Add new reasons
    for reason_id in reason_ids:
        cursor.execute("""
            INSERT INTO job_skip_reasons (job_id, reason_id)
            VALUES (?, ?)
        """, (job_id, reason_id))
    
    conn.commit()
    conn.close()
    
    return {"message": "Job skipped successfully"}

@app.post("/api/jobs/{job_id}/unskip")
async def unskip_job(job_id: int):
    """Unskip a job (reset to new_listing)."""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        UPDATE jobs 
        SET status = 'new_listing', interested = NULL 
        WHERE id = ?
    """, (job_id,))
    
    # Clear skip reasons
    cursor.execute("DELETE FROM job_skip_reasons WHERE job_id = ?", (job_id,))
    
    conn.commit()
    conn.close()
    
    return {"message": "Job unskipped successfully"}


@app.post("/api/jobs/{job_id}/reparse")
async def reparse_job(job_id: int):
    """Delete existing application folder and recreate scaffold from current DB values."""
    import shutil

    conn = get_db()
    cursor = conn.cursor()

    try:
        cursor.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
        job = cursor.fetchone()
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        job = dict(job)

        cursor.execute("SELECT folder_path FROM applications WHERE job_id = ?", (job_id,))
        app_row = cursor.fetchone()

        # Delete old folder if it exists
        if app_row and app_row["folder_path"]:
            old_folder_abs = os.path.join(REPO_ROOT, app_row["folder_path"])
            if os.path.exists(old_folder_abs):
                shutil.rmtree(old_folder_abs)

        # Rebuild folder name from current DB values
        today = date.today().isoformat()
        folder_name = f"{today}-{job['company'].replace(' ', '-')}-{job['role'].replace(' ', '-')}"
        folder_abs = os.path.join(APPLICATIONS_BASE, folder_name)
        folder_rel = os.path.join("applications", folder_name)

        os.makedirs(os.path.join(folder_abs, "INTERVIEW_PREP"), exist_ok=True)

        jd_content = f"# {job['role']} — {job['company']}\n\n**URL:** {job['job_url'] or ''}\n\n"
        if job.get("description"):
            jd_content += job["description"]
        with open(os.path.join(folder_abs, "JOB_DESCRIPTION.md"), "w") as f:
            f.write(jd_content)

        with open(os.path.join(folder_abs, "INTERVIEW_PREP", "prep.md"), "w") as f:
            f.write(f"# Interview Prep — {job['role']} at {job['company']}\n\n## Questions\n\n## Notes\n")

        jd_rel = os.path.join(folder_rel, "JOB_DESCRIPTION.md")

        if app_row:
            cursor.execute("""
                UPDATE applications
                SET folder_path = ?, job_description_path = ?
                WHERE job_id = ?
            """, (folder_rel, jd_rel, job_id))
        else:
            cursor.execute("""
                INSERT INTO applications (job_id, folder_path, job_description_path, status)
                VALUES (?, ?, ?, 'draft')
            """, (job_id, folder_rel, jd_rel))

        conn.commit()
        return {"success": True, "folder_path": folder_rel}

    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Reparse failed: {str(e)}")
    finally:
        conn.close()


@app.get("/api/settings/ai")
async def get_ai_settings():
    return {
        "provider": get_setting("ai_provider", "openrouter"),
        "model":    get_setting("ai_model",    "anthropic/claude-sonnet-4-6"),
    }

@app.put("/api/settings/ai")
async def update_ai_settings(body: dict):
    if "provider" in body: set_setting("ai_provider", body["provider"])
    if "model"    in body: set_setting("ai_model",    body["model"])
    return {"success": True}

@app.get("/api/providers")
async def list_providers():
    from api.providers.registry import AVAILABLE_PROVIDERS
    return AVAILABLE_PROVIDERS


@app.get("/api/settings/skills-profile")
async def get_skills_profile():
    import json
    raw = get_setting("skills_profile", "{}")
    try:
        return json.loads(raw)
    except Exception:
        return {}


@app.put("/api/settings/skills-profile")
async def update_skills_profile(body: dict):
    import json
    set_setting("skills_profile", json.dumps(body))
    return {"success": True}


SCORING_PROMPT_TEMPLATE = """You are a technical career coach scoring job fit for a Senior DevOps / Cloud Architect.

ENGINEER SKILLS MATRIX:
{skills_matrix}

JOB TO SCORE:
Company: {company}
Role: {role}
Description:
{description}

Respond with valid JSON only (no markdown fences, no explanation outside the JSON):
{{
  "score": <integer 0-100>,
  "strengths": ["<matched skill 1>", "<matched skill 2>", "<matched skill 3>"],
  "gaps": ["<missing/weak skill 1>", "<missing/weak skill 2>", "<missing/weak skill 3>"],
  "verdict": "<strong_match|good_match|stretch|skip>",
  "summary": "<one sentence explaining the score>"
}}

Scoring guide:
80-100: Strong match — 70%+ of required skills present, no blockers
60-79: Good match — core skills present, 1-2 addressable gaps
40-59: Stretch — meaningful gaps but worth applying
<40: Skip — too many fundamental gaps
"""


def _format_skills_matrix(profile: dict) -> str:
    import json
    lines = []
    for level, skills in profile.items():
        if skills:
            lines.append(f"{level.upper()}:")
            for s in skills:
                lines.append(f"  - {s}")
    return "\n".join(lines) if lines else json.dumps(profile)


def _fetch_description_via_firecrawl(url: str) -> str:
    """Try to fetch job description via Firecrawl. Returns empty string on failure."""
    import requests as _req
    try:
        resp = _req.post(
            f"{FIRECRAWL_URL}/v1/scrape",
            json={"url": url, "formats": ["markdown"], "waitFor": 2000},
            timeout=30,
        )
        if resp.ok:
            return resp.json().get("data", {}).get("markdown", "") or ""
    except Exception:
        pass
    return ""


@app.post("/api/jobs/{job_id}/score")
async def score_job(job_id: int):
    """Score job fit using AI against the engineer's skills profile."""
    import json
    import re as _re

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
    job = cursor.fetchone()
    if not job:
        conn.close()
        raise HTTPException(status_code=404, detail="Job not found")
    job = dict(job)

    # Get description — try Firecrawl if too short
    description = job.get("description") or ""
    if len(description) < 100 and job.get("job_url"):
        scraped = _fetch_description_via_firecrawl(job["job_url"])
        if scraped:
            description = scraped

    # Read skills profile
    skills_raw = get_setting("skills_profile", "{}")
    try:
        skills_profile = json.loads(skills_raw)
    except Exception:
        skills_profile = {}
    skills_matrix = _format_skills_matrix(skills_profile)

    # Resolve provider/model from DB settings
    from api.providers.registry import get_provider
    provider_name = get_setting("ai_provider", "openrouter")
    model_name = get_setting("ai_model", "anthropic/claude-sonnet-4-6")

    try:
        provider = get_provider(provider_name, model_name)
    except ValueError as e:
        conn.close()
        raise HTTPException(status_code=400, detail=str(e))

    prompt = SCORING_PROMPT_TEMPLATE.format(
        skills_matrix=skills_matrix,
        company=job["company"],
        role=job["role"],
        description=description[:6000],  # cap to avoid token overflow
    )

    try:
        raw_response = provider.generate(prompt, max_tokens=600)
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=f"AI scoring failed: {e}")

    # Parse JSON — handle markdown fences as fallback
    json_match = _re.search(r'\{[\s\S]*\}', raw_response)
    if not json_match:
        conn.close()
        raise HTTPException(status_code=500, detail="AI response did not contain valid JSON")

    try:
        result = json.loads(json_match.group())
    except json.JSONDecodeError as e:
        conn.close()
        raise HTTPException(status_code=500, detail=f"Failed to parse AI JSON: {e}")

    fit_score = int(result.get("score", 0))
    fit_strengths = json.dumps(result.get("strengths", []))
    fit_gaps = json.dumps(result.get("gaps", []))
    fit_verdict = result.get("verdict", "")
    fit_summary = result.get("summary", "")
    fit_score_model = f"{provider_name}/{model_name}"
    fit_score_date = datetime.now().isoformat()

    cursor.execute("""
        UPDATE jobs
        SET fit_score = ?, fit_strengths = ?, fit_gaps = ?, fit_verdict = ?,
            fit_summary = ?, fit_score_model = ?, fit_score_date = ?
        WHERE id = ?
    """, (fit_score, fit_strengths, fit_gaps, fit_verdict,
          fit_summary, fit_score_model, fit_score_date, job_id))
    conn.commit()
    conn.close()

    return {
        "job_id": job_id,
        "fit_score": fit_score,
        "fit_strengths": result.get("strengths", []),
        "fit_gaps": result.get("gaps", []),
        "fit_verdict": fit_verdict,
        "fit_summary": fit_summary,
        "fit_score_model": fit_score_model,
        "fit_score_date": fit_score_date,
    }


@app.post("/api/jobs/{job_id}/process")
async def process_job(job_id: int, request: ProcessRequest = None):
    """Generate tailored resume + cover letter using configured AI provider, then convert to DOCX."""
    import sys
    sys.path.insert(0, REPO_ROOT)
    from process_applications import convert_md_to_docx, create_cover_letter_doc, shorten_role_name

    if request is None:
        request = ProcessRequest()

    conn = get_db()
    cursor = conn.cursor()

    try:
        cursor.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
        job = cursor.fetchone()
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        job = dict(job)

        # Freeze guard: never regenerate applied jobs
        if job["status"] == "applied":
            raise HTTPException(status_code=400, detail="Cannot regenerate an already-applied job")

        # Guard: must be interested or to_apply (to_apply is not in live DB but keep for safety)
        if job["status"] not in ("interested", "to_apply", "ready_to_apply"):
            raise HTTPException(status_code=400, detail=f"Job status '{job['status']}' is not eligible for generation")

        cursor.execute("SELECT * FROM applications WHERE job_id = ?", (job_id,))
        app_row = cursor.fetchone()
        if not app_row:
            raise HTTPException(status_code=400, detail="No application folder found — run Reparse first")
        app_row = dict(app_row)

        folder_rel = app_row["folder_path"]
        folder_abs = os.path.join(REPO_ROOT, folder_rel)
        jd_abs = os.path.join(folder_abs, "JOB_DESCRIPTION.md")

        if not os.path.exists(jd_abs):
            raise HTTPException(status_code=400, detail="JOB_DESCRIPTION.md not found in application folder")

        # Read inputs
        with open(jd_abs, "r") as f:
            jd_content = f.read()

        base_resume_path = os.path.join(REPO_ROOT, "base_resume", "Prasanth_Miriyala_Base_Resume_2025.txt")
        if not os.path.exists(base_resume_path):
            raise HTTPException(status_code=500, detail="Base resume text not found")
        with open(base_resume_path, "r") as f:
            base_resume_content = f.read()

        company = job["company"]
        role = job["role"]
        current_date = date.today().strftime("%B %d, %Y")

        # Set status → generating immediately
        cursor.execute("UPDATE jobs SET status = 'generating' WHERE id = ?", (job_id,))
        conn.commit()

        # Resolve provider/model: request body > DB default
        from api.providers.registry import get_provider
        provider_name = request.provider or get_setting("ai_provider", "openrouter")
        model_name    = request.model    or get_setting("ai_model",    "anthropic/claude-sonnet-4-6")

        try:
            provider = get_provider(provider_name, model_name)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

        # --- Generate tailored resume ---
        resume_prompt = f"""You are a professional resume writer tailoring a DevOps engineer's resume for a specific job.

Rules:
- Write a 2-3 sentence professional summary specific to this company and role
- Modify at least 3 bullet points to directly address requirements in the job description
- Naturally incorporate at least 5 keywords from the job description
- Preserve the exact markdown structure of the base resume (headings, bold formatting)
- ALL job experience descriptions MUST use markdown bullet points (- ) — never prose paragraphs
- Do NOT copy the base resume verbatim — it must be clearly tailored
- Output ONLY the complete markdown resume, nothing else
{HUMANIZATION_RULES}
Base Resume:
{base_resume_content}

Job Description:
{jd_content}

Company: {company}
Role: {role}"""

        resume_md_content = provider.generate(resume_prompt, max_tokens=4096)

        # --- Generate cover letter ---
        cl_prompt = f"""Write a professional cover letter in markdown format for this job application.

Format:
# Prasanth Miriyala
904-434-2894 | Prasanth.p515@gmail.com | linkedin.com/in/prasanthmiriyala

{current_date}

Hiring Manager
{company}

Dear Hiring Team,

[3 tailored body paragraphs referencing specific JD requirements and candidate's experience]

Sincerely,
Prasanth Miriyala
{HUMANIZATION_RULES}
Rules:
- Reference specific technologies and requirements from the JD
- First paragraph: express genuine interest in the role (asking for the job, not offering help)
- Second paragraph: 2-3 specific accomplishments matching JD needs (with specific metrics)
- Third paragraph: why this company excites you + simple, direct ask to connect
- Tone: natural, warm, first-person — like a confident human wrote it, NOT corporate boilerplate
- NEVER use: "I would welcome the chance", "I am happy to connect at your convenience", "work worth doing", mission-statement openers, or any phrase that sounds like you're offering them a favor
- NEVER use: "Hiring Manager" as salutation — use "Dear Hiring Team," instead
- NEVER use clichés: "highly dedicated", "results-driven", "passionate", "self-starter", "team player", "go-getter", "dynamic", "detail-oriented", "hard-working", "proven track record"
- Instead of clichés, show concrete accomplishments with numbers and specific tools
- Closing should clearly ask for the opportunity, not offer yourself as a service
- Output ONLY the markdown, nothing else

Job Description:
{jd_content}

Company: {company}
Role: {role}"""

        cl_md_content = provider.generate(cl_prompt, max_tokens=2048)

        # Archive previous .md files with their model suffix before overwriting
        resume_md_abs = os.path.join(folder_abs, "Tailored_Resume.md")
        cl_md_abs = os.path.join(folder_abs, "Tailored_Cover_Letter.md")
        if os.path.exists(resume_md_abs) or os.path.exists(cl_md_abs):
            prev_gen = cursor.execute(
                "SELECT model_used FROM ai_generations WHERE application_id = ? ORDER BY created_at DESC LIMIT 1",
                (app_row["id"],)
            ).fetchone()
            if prev_gen:
                prev_label = prev_gen["model_used"].split("/")[-1]
                if os.path.exists(resume_md_abs):
                    os.rename(resume_md_abs, resume_md_abs.replace(".md", f"_{prev_label}.md"))
                if os.path.exists(cl_md_abs):
                    os.rename(cl_md_abs, cl_md_abs.replace(".md", f"_{prev_label}.md"))

        # Write new markdown files
        with open(resume_md_abs, "w") as f:
            f.write(resume_md_content)
        with open(cl_md_abs, "w") as f:
            f.write(cl_md_content)

        resume_md_rel = os.path.join(folder_rel, "Tailored_Resume.md")
        cl_md_rel = os.path.join(folder_rel, "Tailored_Cover_Letter.md")

        # Build DOCX output paths
        short_role = shorten_role_name(role)
        safe_short_role = short_role.replace(" ", "_").replace("/", "-")
        resume_filename = f"Prasanth_Miriyala_{safe_short_role}_2026.docx"
        cl_filename = f"Prasanth_Miriyala_{safe_short_role}_Cover_Letter_2026.docx"
        resume_docx_abs = os.path.join(folder_abs, resume_filename)
        cl_docx_abs = os.path.join(folder_abs, cl_filename)
        resume_docx_rel = os.path.join(folder_rel, resume_filename)
        cl_docx_rel = os.path.join(folder_rel, cl_filename)

        template_path = os.path.join(REPO_ROOT, "base_resume", "Prasanth_Miriyala_2025_DevOps.docx")

        # Convert to DOCX
        docx_error = None
        try:
            convert_md_to_docx(resume_md_abs, template_path, resume_docx_abs)
            create_cover_letter_doc(company, role, cl_docx_abs, md_path=cl_md_abs)
        except Exception as docx_ex:
            docx_error = str(docx_ex)

        # Update applications row
        cursor.execute("""
            UPDATE applications
            SET resume_md_path = ?,
                cover_letter_md_path = ?,
                resume_docx_path = ?,
                cover_letter_docx_path = ?
            WHERE job_id = ?
        """, (resume_md_rel, cl_md_rel, resume_docx_rel, cl_docx_rel, job_id))

        # Update job status
        cursor.execute("UPDATE jobs SET status = 'ready_to_apply' WHERE id = ?", (job_id,))

        # Log to ai_generations
        app_id = app_row["id"]
        cursor.execute("""
            INSERT INTO ai_generations (application_id, generation_type, model_used, approved)
            VALUES (?, 'both', ?, 0)
        """, (app_id, f"{provider_name}/{model_name}"))

        conn.commit()

        result = {
            "success": True,
            "resume_md": resume_md_rel,
            "cover_letter_md": cl_md_rel,
            "resume_docx": resume_docx_rel,
            "cover_letter_docx": cl_docx_rel,
            "folder_path": folder_rel,
        }
        if docx_error:
            result["docx_error"] = docx_error
        return result

    except HTTPException:
        raise
    except Exception as e:
        # Revert to interested on any failure (AI or otherwise)
        print(f"[process_job] Error for job {job_id}: {e}")
        try:
            cursor.execute("UPDATE jobs SET status = 'interested' WHERE id = ?", (job_id,))
            conn.commit()
        except Exception:
            pass
        raise HTTPException(status_code=500, detail=f"Process failed: {str(e)}")
    finally:
        conn.close()


@app.delete("/api/jobs/{job_id}")
async def delete_job(job_id: int):
    """Delete job from DB and remove its application folder from disk."""
    import shutil

    conn = get_db()
    cursor = conn.cursor()

    try:
        cursor.execute("SELECT id FROM jobs WHERE id = ?", (job_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Job not found")

        cursor.execute("SELECT folder_path FROM applications WHERE job_id = ?", (job_id,))
        app_row = cursor.fetchone()

        if app_row and app_row["folder_path"]:
            folder_abs = os.path.join(REPO_ROOT, app_row["folder_path"])
            if os.path.exists(folder_abs):
                shutil.rmtree(folder_abs)

        cursor.execute("DELETE FROM applications WHERE job_id = ?", (job_id,))
        cursor.execute("DELETE FROM job_skip_reasons WHERE job_id = ?", (job_id,))
        cursor.execute("DELETE FROM jobs WHERE id = ?", (job_id,))

        conn.commit()
        return {"success": True, "message": "Job deleted"}

    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Delete failed: {str(e)}")
    finally:
        conn.close()


@app.get("/api/jobs/{job_id}/skip-reasons")
async def get_job_skip_reasons(job_id: int):
    """Get skip reasons for a specific job."""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT sr.* 
        FROM skip_reasons sr
        JOIN job_skip_reasons jsr ON sr.id = jsr.reason_id
        WHERE jsr.job_id = ?
    """, (job_id,))
    
    reasons = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return reasons

FIRECRAWL_URL = os.getenv("FIRECRAWL_URL", "http://localhost:3002")

KNOWN_ATS_DOMAINS = [
    'greenhouse.io', 'lever.co', 'workday.com', 'myworkdayjobs.com',
    'bamboohr.com', 'smartrecruiters.com', 'ashbyhq.com', 'jobvite.com',
    'icims.com', 'taleo.net', 'successfactors.com', 'recruitee.com',
    'jazz.co', 'breezy.hr',
]


def _rank_url(url: str) -> tuple:
    """Returns (rank, label). Lower rank = better."""
    import re as _re
    if any(d in url for d in KNOWN_ATS_DOMAINS):
        ats = next(d for d in KNOWN_ATS_DOMAINS if d in url)
        return (1, f"Apply Direct ({ats.split('.')[0].title()})")
    if _re.search(r'/(careers|jobs)/[^/]', url, _re.IGNORECASE):
        return (2, "Company Careers Page")
    if 'glassdoor.com' in url:
        return (3, "Glassdoor")
    if any(d in url for d in ['builtin.com', 'dice.com', 'ziprecruiter.com']):
        return (3, "Job Board")
    if 'linkedin.com' in url:
        return (5, "LinkedIn (may expire)")
    if 'indeed.com' in url:
        return (5, "Indeed (links expire)")
    return (4, "Other")


DEAD_URL_PATTERNS = [
    'errorpage', 'error-page', 'error_page', '/404', 'not-found',
    'notfound', 'unavailable', 'expired', 'job-closed', 'position-closed',
    'page-not-found', 'jobs/search', 'careers/search',
]

DEAD_CONTENT_PATTERNS = [
    'job is no longer available', 'position has been filled',
    'this job has expired', 'no longer accepting applications',
    'job posting has been removed', 'page not found',
    'this position has been filled', 'job listing is no longer active',
    "we're sorry", 'posting not found',
]

AUTH_REDIRECT_PATTERNS = [
    'linkedin.com/login', 'linkedin.com/authwall',
    '/login?', '/signin?', 'auth?redirect',
]

BROWSER_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"


def _check_link_firecrawl(url: str):
    """Returns True (live), False (dead), None (auth-required or Firecrawl unavailable)."""
    import requests as _req
    try:
        resp = _req.post(
            f"{FIRECRAWL_URL}/v1/scrape",
            json={"url": url, "formats": ["markdown"], "waitFor": 2000},
            timeout=30,
        )
        if not resp.ok:
            return None

        data = resp.json().get("data", {})
        final_url = (data.get("metadata", {}).get("url", url) or url).lower()
        content = (data.get("markdown", "") or "").lower()[:5000]

        if any(p in final_url for p in AUTH_REDIRECT_PATTERNS):
            return None
        if any(p in final_url for p in DEAD_URL_PATTERNS):
            return False
        if any(p in content for p in DEAD_CONTENT_PATTERNS):
            return False
        if not data.get("markdown"):
            return None
        return True
    except Exception:
        return None


def _check_link_requests(url: str):
    """Fallback check using requests.GET. Returns True/False/None."""
    import requests as _req
    try:
        r = _req.get(url, timeout=10, allow_redirects=True, headers={"User-Agent": BROWSER_UA})
        final_url = r.url.lower()
        body = r.text[:3000].lower()
        if any(p in final_url for p in AUTH_REDIRECT_PATTERNS):
            return None
        if any(p in final_url for p in DEAD_URL_PATTERNS):
            return False
        if any(p in body for p in DEAD_CONTENT_PATTERNS):
            return False
        if r.status_code >= 400:
            return False
        return True
    except _req.Timeout:
        return None
    except _req.RequestException:
        return False


@app.post("/api/jobs/{job_id}/verify-link")
async def verify_job_link(job_id: int):
    """Verify if job posting link is still active."""
    from datetime import datetime

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT job_url FROM jobs WHERE id = ?", (job_id,))
    job = cursor.fetchone()

    if not job or not job['job_url']:
        conn.close()
        raise HTTPException(status_code=404, detail="Job or job URL not found")

    # Try Firecrawl first; fall back to plain requests.GET
    is_active = _check_link_firecrawl(job['job_url'])
    if is_active is None:
        is_active = _check_link_requests(job['job_url'])

    # Update database (None stored as NULL — means "unknown / auth-walled")
    cursor.execute("""
        UPDATE jobs
        SET link_verified = ?, link_last_checked = ?
        WHERE id = ?
    """, (is_active, datetime.now(), job_id))

    conn.commit()
    conn.close()

    return {
        "job_id": job_id,
        "link_verified": is_active,
        "checked_at": datetime.now().isoformat()
    }

@app.post("/api/jobs/{job_id}/find-url")
async def find_job_url(job_id: int):
    """Search for direct ATS/company links for a job using Firecrawl."""
    import requests as _req
    from urllib.parse import quote_plus

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT company, role FROM jobs WHERE id = ?", (job_id,))
    job = cursor.fetchone()
    conn.close()

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    company = job["company"]
    role = job["role"]
    query = f'{company} {role} job apply'
    google_search_url = f"https://www.google.com/search?q={quote_plus(query)}"

    candidates = []
    try:
        resp = _req.post(
            f"{FIRECRAWL_URL}/v1/search",
            json={"query": query, "limit": 8},
            timeout=20,
        )
        if resp.ok:
            results = resp.json().get("data", [])
            seen = set()
            raw_candidates = []
            for r in results:
                url = r.get("url", "")
                if not url or url in seen:
                    continue
                seen.add(url)
                rank, label = _rank_url(url)
                raw_candidates.append({"url": url, "label": label, "rank": rank})
                # Also extract ATS links from markdown content
                import re as _re
                markdown = r.get("markdown", "") or ""
                for ats_domain in KNOWN_ATS_DOMAINS:
                    for m in _re.finditer(rf'https?://[^\s\)\"\']+{_re.escape(ats_domain)}[^\s\)\"\']*', markdown):
                        ats_url = m.group(0).rstrip('.,;')
                        if ats_url not in seen:
                            seen.add(ats_url)
                            rank2, label2 = _rank_url(ats_url)
                            raw_candidates.append({"url": ats_url, "label": label2, "rank": rank2})

            # Sort by rank
            raw_candidates.sort(key=lambda x: x["rank"])

            # Filter out low-quality links if better ones exist
            best_rank = raw_candidates[0]["rank"] if raw_candidates else 99
            if best_rank <= 2:
                raw_candidates = [c for c in raw_candidates if c["rank"] <= 3]

            # Mark recommended, cap at 5
            for i, c in enumerate(raw_candidates[:5]):
                c["recommended"] = (i == 0)
                candidates.append(c)
    except Exception:
        pass  # Firecrawl unavailable — return empty candidates

    return {"candidates": candidates, "google_search_url": google_search_url}


@app.get("/api/files/{file_type}/{app_id}")
async def download_file(file_type: str, app_id: int):
    """Download resume or cover letter DOCX file."""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM applications WHERE id = ?", (app_id,))
    application = cursor.fetchone()
    conn.close()
    
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    if file_type == "resume":
        file_path = application['resume_docx_path']
    elif file_type == "cover_letter":
        file_path = application['cover_letter_docx_path']
    else:
        raise HTTPException(status_code=400, detail="Invalid file type")
    
    if not file_path or not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(file_path)


# Job Discovery Endpoints
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from job_discovery.service import DiscoveryService
from job_discovery.scheduler import get_scheduler

discovery_service = DiscoveryService(DB_PATH)
discovery_scheduler = get_scheduler(DB_PATH)

INITIAL_SKILLS_PROFILE = """{
  "expert": [
    "AWS: EC2, ECS, EKS, RDS/Aurora, CloudFront, S3, Lambda, CDK, CloudFormation",
    "CI/CD: GitLab CI/CD (shared templates, parent/child pipelines), Jenkins",
    "IaC: AWS CDK (Python), CloudFormation, Terraform",
    "Containers: Docker, ECS/ECR, Kubernetes, Helm, EKS, Rancher",
    "Observability: CloudWatch, Splunk, Prometheus, Grafana",
    "Security: IAM, KMS, Secrets Manager, SSM, secrets rotation",
    "Scripting: Python, Bash, Node.js"
  ],
  "proficient": [
    "Databases: Oracle, SQL Server, DynamoDB, DocumentDB, Flyway",
    "Config Mgmt: Ansible, Octopus Deploy",
    "Release orchestration, multi-stage CI/CD promotions"
  ],
  "learning": [
    "GCP", "DevSecOps pipelines", "MLOps / SageMaker basics", "ArgoCD"
  ],
  "gaps": [
    "Frontend/React (not a target role)", "Mobile development", "ML modeling", "SAP/Oracle ERP"
  ]
}"""


def _run_startup_migrations():
    """Add fit scoring columns and initial settings rows to the live DB."""
    conn = get_db()
    fit_columns = [
        ("fit_score",       "INTEGER DEFAULT NULL"),
        ("fit_gaps",        "TEXT DEFAULT NULL"),
        ("fit_strengths",   "TEXT DEFAULT NULL"),
        ("fit_verdict",     "TEXT DEFAULT NULL"),
        ("fit_summary",     "TEXT DEFAULT NULL"),
        ("fit_score_model", "TEXT DEFAULT NULL"),
        ("fit_score_date",  "TIMESTAMP DEFAULT NULL"),
    ]
    for col_name, col_def in fit_columns:
        try:
            conn.execute(f"ALTER TABLE jobs ADD COLUMN {col_name} {col_def}")
        except Exception:
            pass  # Column already exists — safe to ignore
    # Insert initial skills_profile if not present
    conn.execute(
        "INSERT INTO settings (key, value) VALUES ('skills_profile', ?) "
        "ON CONFLICT(key) DO NOTHING",
        (INITIAL_SKILLS_PROFILE,)
    )
    conn.commit()
    conn.close()


# Start scheduler on app startup
@app.on_event("startup")
async def startup_event():
    """Initialize scheduler on startup"""
    _run_startup_migrations()
    discovery_scheduler.start()

@app.on_event("shutdown")
async def shutdown_event():
    """Stop scheduler on shutdown"""
    discovery_scheduler.stop()

class DiscoveryRequest(BaseModel):
    sources: Optional[List[str]] = None
    limit: int = 50

@app.post("/api/discovery/run")
async def run_discovery(request: DiscoveryRequest = DiscoveryRequest()):
    """
    Manually trigger job discovery.
    
    Args:
        request: Discovery configuration
        
    Returns:
        Discovery results summary with progress updates
    """
    try:
        results = await discovery_service.discover_jobs(sources=request.sources, limit_per_source=request.limit)
        return {
            "success": True,
            "results": results,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/discovery/sources")
async def get_discovery_sources():
    """Get list of configured job sources."""
    sources = []
    for name, source in discovery_service.sources.items():
        info = source.get_source_info()
        info["enabled"] = source.enabled
        sources.append(info)
    return {"sources": sources}

@app.get("/api/discovery/status")
async def get_discovery_status():
    """Get scheduler status and last run results."""
    return discovery_scheduler.get_status()

@app.post("/api/discovery/run-now")
async def run_discovery_now():
    """Manually trigger scheduled discovery immediately."""
    try:
        discovery_scheduler.run_now()
        return {"success": True, "message": "Discovery triggered"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))



if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
