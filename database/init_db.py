#!/usr/bin/env python3
"""
Database initialization and CSV migration script.

Creates SQLite database from schema and migrates existing CSV data.
"""

import sqlite3
import csv
import os
from pathlib import Path
from datetime import datetime

# Paths
DB_PATH = "database/job_tracker.db"
SCHEMA_PATH = "database/schema.sql"
CSV_PATH = "tracker/applications.csv"
APPLICATIONS_DIR = "applications"


def create_database():
    """Create database from schema file."""
    print("Creating database...")
    
    # Create database directory if needed
    os.makedirs("database", exist_ok=True)
    
    # Connect and execute schema
    conn = sqlite3.connect(DB_PATH)
    with open(SCHEMA_PATH, 'r') as f:
        schema_sql = f.read()
    conn.executescript(schema_sql)
    conn.commit()
    conn.close()
    
    print(f"✅ Database created: {DB_PATH}")


def migrate_csv_to_db():
    """Migrate existing CSV data to SQLite database."""
    if not os.path.exists(CSV_PATH):
        print(f"⚠️  CSV file not found: {CSV_PATH}")
        print("Skipping migration (starting fresh)")
        return
    
    print(f"Migrating data from {CSV_PATH}...")
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    with open(CSV_PATH, 'r') as f:
        reader = csv.DictReader(f)
        
        for row in reader:
            # Insert into jobs table
            cursor.execute("""
                INSERT INTO jobs (
                    company, role, location, work_mode, job_url,
                    posted_date, status, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                row.get('company', ''),
                row.get('role', ''),
                row.get('location', ''),
                row.get('work_mode', 'remote'),
                row.get('job_url', ''),
                row.get('posted_date'),
                row.get('status', 'to_apply'),
                row.get('notes', '')
            ))
            
            job_id = cursor.lastrowid
            
            # Create application entry if files exist
            folder_name = f"{row.get('date_applied', '2026-02-02')} - {row.get('company', '')} - {row.get('role', '')}"
            folder_path = os.path.join(APPLICATIONS_DIR, folder_name)
            
            if os.path.exists(folder_path):
                cursor.execute("""
                    INSERT INTO applications (
                        job_id, folder_path, applied_date, status
                    ) VALUES (?, ?, ?, ?)
                """, (
                    job_id,
                    folder_path,
                    row.get('date_applied'),
                    'submitted' if row.get('status') == 'applied' else 'draft'
                ))
    
    conn.commit()
    conn.close()
    
    print("✅ CSV data migrated successfully")


def scan_existing_applications():
    """Scan applications/ directory and add to database if not already there."""
    print("Scanning existing application folders...")
    
    if not os.path.exists(APPLICATIONS_DIR):
        print(f"⚠️  Applications directory not found: {APPLICATIONS_DIR}")
        return
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    count = 0
    for folder_name in os.listdir(APPLICATIONS_DIR):
        folder_path = os.path.join(APPLICATIONS_DIR, folder_name)
        
        if not os.path.isdir(folder_path) or not " - " in folder_name:
            continue
        
        # Check if already in database
        cursor.execute("SELECT id FROM applications WHERE folder_path = ?", (folder_path,))
        if cursor.fetchone():
            continue  # Already exists
        
        # Parse folder name: YYYY-MM-DD - Company - Role
        parts = folder_name.split(" - ")
        if len(parts) < 3:
            continue
        
        date = parts[0]
        company = parts[1]
        role = " - ".join(parts[2:])
        
        # Create job entry
        cursor.execute("""
            INSERT INTO jobs (company, role, discovered_date, status)
            VALUES (?, ?, ?, 'to_apply')
        """, (company, role, date))
        
        job_id = cursor.lastrowid
        
        # Create application entry
        cursor.execute("""
            INSERT INTO applications (job_id, folder_path, status)
            VALUES (?, ?, 'draft')
        """, (job_id, folder_path))
        
        count += 1
    
    conn.commit()
    conn.close()
    
    print(f"✅ Added {count} existing applications to database")


def print_summary():
    """Print database summary."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM jobs")
    job_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM applications")
    app_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT status, COUNT(*) FROM jobs GROUP BY status")
    status_breakdown = cursor.fetchall()
    
    conn.close()
    
    print("\n" + "="*50)
    print("DATABASE SUMMARY")
    print("="*50)
    print(f"Total Jobs: {job_count}")
    print(f"Total Applications: {app_count}")
    print("\nStatus Breakdown:")
    for status, count in status_breakdown:
        print(f"  {status}: {count}")
    print("="*50 + "\n")


if __name__ == "__main__":
    print("Job Application Database Setup")
    print("="*50)
    
    # Step 1: Create database
    create_database()
    
    # Step 2: Migrate CSV (if exists)
    migrate_csv_to_db()
    
    # Step 3: Scan existing applications
    scan_existing_applications()
    
    # Step 4: Print summary
    print_summary()
    
    print("✅ Database setup complete!")
    print(f"Database location: {DB_PATH}")
