#!/usr/bin/env python3
"""
Script to load job descriptions from JOB_DESCRIPTION.md files into the database.
"""

import sqlite3
import os
from pathlib import Path

DB_PATH = "database/job_tracker.db"
APPLICATIONS_DIR = "applications"

def load_job_descriptions():
    """Load job descriptions from markdown files into database."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Get all application folders
    cursor.execute("""
        SELECT id, job_id, folder_path 
        FROM applications 
        WHERE folder_path IS NOT NULL
    """)
    
    applications = cursor.fetchall()
    
    for app_id, job_id, folder_path in applications:
        jd_path = os.path.join(folder_path, "JOB_DESCRIPTION.md")
        
        if os.path.exists(jd_path):
            with open(jd_path, 'r', encoding='utf-8') as f:
                jd_content = f.read()
            
            # Update jobs table with JD content
            cursor.execute("""
                UPDATE jobs 
                SET notes = ? 
                WHERE id = ?
            """, (jd_content, job_id))
            
            # Update applications table with JD path
            cursor.execute("""
                UPDATE applications 
                SET job_description_path = ? 
                WHERE id = ?
            """, (jd_path, app_id))
            
            print(f"✓ Loaded JD for job_id={job_id} from {jd_path}")
        else:
            print(f"✗ JD not found: {jd_path}")
    
    conn.commit()
    conn.close()
    print(f"\n✅ Loaded job descriptions for {len(applications)} applications")

if __name__ == "__main__":
    load_job_descriptions()
