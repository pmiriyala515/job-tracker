#!/usr/bin/env python3
"""
Database Migration Script for Phase 2.4: Workflow Refinement
Adds new columns and updates status values for the refined workflow.
"""

import sqlite3
import os
from datetime import datetime

# Database path
DB_PATH = os.path.join(os.path.dirname(__file__), "job_tracker.db")

def migrate_database():
    """Apply database migrations for Phase 2.4."""
    print("🔄 Starting database migration for Phase 2.4...")
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        # Step 1: Add new columns to jobs table
        print("\n📝 Adding new columns to jobs table...")
        
        new_columns = [
            ("interested", "BOOLEAN DEFAULT NULL"),
            ("link_verified", "BOOLEAN DEFAULT NULL"),
            ("link_last_checked", "TIMESTAMP"),
            ("response_date", "DATE"),
            ("interview_date", "DATE"),
        ]
        
        for column_name, column_type in new_columns:
            try:
                cursor.execute(f"ALTER TABLE jobs ADD COLUMN {column_name} {column_type}")
                print(f"  ✓ Added column: {column_name}")
            except sqlite3.OperationalError as e:
                if "duplicate column name" in str(e).lower():
                    print(f"  ⚠ Column already exists: {column_name}")
                else:
                    raise
        
        # Step 2: Create skip_reasons table for custom tags
        print("\n📝 Creating skip_reasons table...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS skip_reasons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reason_text TEXT UNIQUE NOT NULL,
                is_default BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Add default skip reasons
        default_reasons = [
            "Link Expired",
            "JD Unclear",
            "Salary Not As Expected",
            "Too High Skill Set",
            "Location Mismatch",
            "Company Culture Concerns"
        ]
        
        for reason in default_reasons:
            cursor.execute("""
                INSERT OR IGNORE INTO skip_reasons (reason_text, is_default)
                VALUES (?, 1)
            """, (reason,))
        
        print(f"  ✓ Created skip_reasons table with {len(default_reasons)} default reasons")
        
        # Step 3: Create job_skip_reasons junction table
        print("\n📝 Creating job_skip_reasons junction table...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS job_skip_reasons (
                job_id INTEGER NOT NULL,
                reason_id INTEGER NOT NULL,
                PRIMARY KEY (job_id, reason_id),
                FOREIGN KEY (job_id) REFERENCES jobs(id),
                FOREIGN KEY (reason_id) REFERENCES skip_reasons(id)
            )
        """)
        print("  ✓ Created job_skip_reasons table")
        
        # Step 4: Recreate jobs table with new status values
        # SQLite doesn't support ALTER TABLE to modify CHECK constraints
        # So we need to recreate the table
        print("\n🔄 Updating status enum (recreating table)...")
        
        # Create new table with updated status enum
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS jobs_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company TEXT NOT NULL,
                role TEXT NOT NULL,
                location TEXT,
                work_mode TEXT CHECK(work_mode IN ('remote', 'hybrid', 'onsite')),
                job_url TEXT UNIQUE,
                posted_date DATE,
                discovered_date DATE DEFAULT CURRENT_DATE,
                status TEXT DEFAULT 'new_listing' CHECK(status IN (
                    'new_listing',              -- New job discovered
                    'skipped',                  -- User skipped this job
                    'interested',               -- User marked as interested
                    'generating',               -- AI generating materials
                    'ready_to_apply',           -- Materials ready for review
                    'applied',                  -- Application submitted
                    'not_responded',            -- No response from company
                    'responded_rejected',       -- Company rejected
                    'interview_phone_screen',   -- Phone/recruiter screen
                    'interview_technical',      -- Technical interview
                    'interview_onsite',         -- Onsite/virtual onsite
                    'interview_rejected',       -- Rejected after interview
                    'offer',                    -- Offer received
                    'ghosted',                  -- Company ghosted
                    'on_hold'                   -- Application on hold
                )),
                eligibility_reason TEXT,
                salary_range TEXT,
                notes TEXT,
                rejection_reason TEXT,
                interested BOOLEAN DEFAULT NULL,
                link_verified BOOLEAN DEFAULT NULL,
                link_last_checked TIMESTAMP,
                response_date DATE,
                interview_date DATE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Copy data from old table to new table, mapping old statuses to new ones
        cursor.execute("""
            INSERT INTO jobs_new 
            SELECT 
                id, company, role, location, work_mode, job_url, posted_date, discovered_date,
                CASE status
                    WHEN 'discovered' THEN 'new_listing'
                    WHEN 'eligible' THEN 'interested'
                    WHEN 'to_apply' THEN 'ready_to_apply'
                    WHEN 'applied' THEN 'applied'
                    WHEN 'rejected' THEN 'responded_rejected'
                    WHEN 'withdrawn' THEN 'skipped'
                    WHEN 'recruiter_screen' THEN 'interview_phone_screen'
                    WHEN 'hiring_manager_screen' THEN 'interview_technical'
                    WHEN 'interview_round_1' THEN 'interview_technical'
                    WHEN 'interview_round_2' THEN 'interview_onsite'
                    WHEN 'interview_round_3' THEN 'interview_onsite'
                    WHEN 'onsite_or_virtual_onsite' THEN 'interview_onsite'
                    ELSE status
                END as status,
                eligibility_reason, salary_range, notes, rejection_reason,
                interested, link_verified, link_last_checked, response_date, interview_date,
                created_at, updated_at
            FROM jobs
        """)
        
        # Drop old table and rename new one
        cursor.execute("DROP TABLE jobs")
        cursor.execute("ALTER TABLE jobs_new RENAME TO jobs")
        
        print("  ✓ Updated jobs table with new status enum")
        
        # Step 5: Set interested flag based on status
        print("\n🏷️  Setting interested flags...")
        
        cursor.execute("""
            UPDATE jobs 
            SET interested = 1 
            WHERE status IN ('interested', 'generating', 'ready_to_apply', 'applied', 
                           'not_responded', 'responded_rejected', 
                           'interview_phone_screen', 'interview_technical', 
                           'interview_onsite', 'interview_rejected', 'offer')
        """)
        print(f"  ✓ Marked {cursor.rowcount} jobs as interested")
        
        cursor.execute("""
            UPDATE jobs 
            SET interested = 0 
            WHERE status = 'skipped'
        """)
        print(f"  ✓ Marked {cursor.rowcount} jobs as not interested (skipped)")
        
        # Step 6: Verify migration
        print("\n✅ Verifying migration...")
        
        cursor.execute("SELECT status, COUNT(*) FROM jobs GROUP BY status")
        status_counts = cursor.fetchall()
        
        print("\n📊 Current job status distribution:")
        for status, count in status_counts:
            print(f"  - {status}: {count}")
        
        # Commit changes
        conn.commit()
        print("\n🎉 Migration completed successfully!")
        
    except Exception as e:
        conn.rollback()
        print(f"\n❌ Migration failed: {e}")
        raise
    finally:
        conn.close()

def verify_schema():
    """Verify the schema has been updated correctly."""
    print("\n🔍 Verifying schema...")
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Get jobs table info
    cursor.execute("PRAGMA table_info(jobs)")
    columns = cursor.fetchall()
    
    print("\n📋 Jobs table columns:")
    for col in columns:
        col_id, name, col_type, not_null, default, pk = col
        print(f"  - {name} ({col_type})")
    
    # Get skip_reasons count
    cursor.execute("SELECT COUNT(*) FROM skip_reasons")
    reason_count = cursor.fetchone()[0]
    print(f"\n📋 Skip reasons: {reason_count} total")
    
    conn.close()

if __name__ == "__main__":
    migrate_database()
    verify_schema()
