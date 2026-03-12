-- Job Application Tracking Database Schema
-- Replaces tracker/applications.csv with relational database

-- Jobs table: All discovered job postings
CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company TEXT NOT NULL,
    role TEXT NOT NULL,
    location TEXT,
    work_mode TEXT CHECK(work_mode IN ('remote', 'hybrid', 'onsite')),
    job_url TEXT UNIQUE,
    posted_date DATE,
    discovered_date DATE DEFAULT CURRENT_DATE,
    status TEXT DEFAULT 'discovered' CHECK(status IN (
        'discovered',      -- Found by scraper, not yet reviewed
        'eligible',        -- Passed eligibility gates
        'to_apply',        -- Ready to apply
        'applied',         -- Application submitted
        'recruiter_screen',
        'hiring_manager_screen',
        'interview_round_1',
        'interview_round_2',
        'interview_round_3',
        'onsite_or_virtual_onsite',
        'offer',
        'rejected',
        'withdrawn',
        'ghosted',
        'on_hold'
    )),
    eligibility_reason TEXT,  -- Why eligible or why skipped
    salary_range TEXT,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Applications table: Generated application materials
CREATE TABLE IF NOT EXISTS applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id INTEGER NOT NULL,
    folder_path TEXT UNIQUE,  -- applications/YYYY-MM-DD - Company - Role/
    resume_md_path TEXT,      -- Tailored_Resume.md
    cover_letter_md_path TEXT, -- Tailored_Cover_Letter.md
    resume_docx_path TEXT,    -- Generated DOCX
    cover_letter_docx_path TEXT, -- Generated DOCX
    job_description_path TEXT, -- JOB_DESCRIPTION.md
    applied_date DATE,
    status TEXT DEFAULT 'draft' CHECK(status IN ('draft', 'ready', 'submitted')),
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE
);

-- Interview tracking
CREATE TABLE IF NOT EXISTS interviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    application_id INTEGER NOT NULL,
    interview_type TEXT CHECK(interview_type IN (
        'recruiter_screen',
        'hiring_manager_screen',
        'technical_phone',
        'technical_onsite',
        'behavioral',
        'system_design',
        'coding',
        'final_round',
        'other'
    )),
    scheduled_date DATETIME,
    completed BOOLEAN DEFAULT 0,
    feedback TEXT,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (application_id) REFERENCES applications(id) ON DELETE CASCADE
);

-- AI generation history (for audit trail)
CREATE TABLE IF NOT EXISTS ai_generations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    application_id INTEGER NOT NULL,
    generation_type TEXT CHECK(generation_type IN ('resume', 'cover_letter', 'both')),
    model_used TEXT,  -- gemini-2.0-flash, claude-3-5-sonnet, etc.
    prompt TEXT,
    response TEXT,
    approved BOOLEAN DEFAULT 0,
    human_edits TEXT,  -- What was changed after AI generation
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (application_id) REFERENCES applications(id) ON DELETE CASCADE
);

-- Outreach tracking
CREATE TABLE IF NOT EXISTS outreach (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    application_id INTEGER NOT NULL,
    outreach_type TEXT CHECK(outreach_type IN ('email', 'linkedin', 'referral', 'other')),
    contact_name TEXT,
    contact_role TEXT,
    message_sent TEXT,
    sent_date DATE,
    response_received BOOLEAN DEFAULT 0,
    response_date DATE,
    response_text TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (application_id) REFERENCES applications(id) ON DELETE CASCADE
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status);
CREATE INDEX IF NOT EXISTS idx_jobs_company ON jobs(company);
CREATE INDEX IF NOT EXISTS idx_jobs_discovered_date ON jobs(discovered_date DESC);
CREATE INDEX IF NOT EXISTS idx_applications_job_id ON applications(job_id);
CREATE INDEX IF NOT EXISTS idx_applications_status ON applications(status);
CREATE INDEX IF NOT EXISTS idx_interviews_application_id ON interviews(application_id);
CREATE INDEX IF NOT EXISTS idx_ai_generations_application_id ON ai_generations(application_id);

-- Triggers to update updated_at timestamp
CREATE TRIGGER IF NOT EXISTS update_jobs_timestamp 
AFTER UPDATE ON jobs
BEGIN
    UPDATE jobs SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER IF NOT EXISTS update_applications_timestamp 
AFTER UPDATE ON applications
BEGIN
    UPDATE applications SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;
