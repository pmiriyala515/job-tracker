"""
Phase 3 Database Migration

Adds fields for job discovery automation:
- source (where job was discovered from)
- raw_location (original location string)
- raw_work_mode (original work mode string)
- skip_reason (why job was skipped if not eligible)
- duplicate_of (reference to original if duplicate)
- description (full job description text)
"""

import sqlite3
import os


def migrate_database(db_path: str):
    """
    Apply Phase 3 migration to database.
    
    Args:
        db_path: Path to SQLite database file
    """
    print(f"Migrating database: {db_path}")
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Check which columns already exist
        cursor.execute("PRAGMA table_info(jobs)")
        existing_columns = {row[1] for row in cursor.fetchall()}
        
        # Add new columns if they don't exist
        migrations = [
            ("source", "TEXT"),  # 'remotive', 'adzuna', 'greenhouse_scraper', etc.
            ("raw_location", "TEXT"),  # Original location string from source
            ("raw_work_mode", "TEXT"),  # Original work mode string from source
            ("skip_reason", "TEXT"),  # If skipped, why?
            ("duplicate_of", "INTEGER"),  # Foreign key to original job if duplicate
            ("description", "TEXT"),  # Full job description
        ]
        
        for column_name, column_type in migrations:
            if column_name not in existing_columns:
                print(f"  Adding column: {column_name} ({column_type})")
                cursor.execute(f"ALTER TABLE jobs ADD COLUMN {column_name} {column_type}")
            else:
                print(f"  Column already exists: {column_name}")
        
        # Create index on source for faster filtering
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_jobs_source ON jobs(source)
        """)
        print("  Created index: idx_jobs_source")
        
        # Create index on duplicate_of for faster duplicate lookups
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_jobs_duplicate_of ON jobs(duplicate_of)
        """)
        print("  Created index: idx_jobs_duplicate_of")
        
        conn.commit()
        print("✓ Migration completed successfully")
        
    except Exception as e:
        print(f"✗ Migration failed: {e}")
        conn.rollback()
        raise
    
    finally:
        conn.close()


if __name__ == "__main__":
    # Default database path
    db_path = os.path.join(
        os.path.dirname(__file__),
        "job_tracker.db"
    )
    
    if os.path.exists(db_path):
        migrate_database(db_path)
    else:
        print(f"Database not found: {db_path}")
        print("Please run the database initialization first.")
