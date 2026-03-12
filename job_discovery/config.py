"""
Configuration for Job Discovery

Centralized configuration for job sources, schedules, and settings.
"""

import os
from typing import List
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Job Sources Configuration
ENABLED_SOURCES = os.getenv("JOB_DISCOVERY_SOURCES", "remotive,adzuna,ai_search").split(",")

# Adzuna API Credentials (required — set in .env)
ADZUNA_APP_ID = os.getenv("ADZUNA_APP_ID")
ADZUNA_APP_KEY = os.getenv("ADZUNA_APP_KEY")

# Gemini API Configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_JOBS_PER_RUN = int(os.getenv("GEMINI_JOBS_PER_RUN", "10"))

# Target Roles (expanded to catch more variations)
TARGET_ROLES = [
    "DevOps Engineer",
    "Site Reliability Engineer",
    "SRE",
    "Platform Engineer",
    "Cloud Engineer",
    "Infrastructure Engineer",
    "Systems Engineer",
    "Automation Engineer",
    "Kubernetes Engineer",
    "AWS Engineer",
    "Azure Engineer",
    "GCP Engineer",
    "Release Engineer",
    "Build Engineer",
]

# Greenhouse Companies to Scrape
GREENHOUSE_COMPANIES = [
    "airbnb",
    "doordash",
    "stripe",
    "coinbase",
    "robinhood",
    "databricks",
    "figma",
    "notion",
    "airtable",
    "plaid",
    "reddit",
    "discord",
    "gitlab",
    "hashicorp",
    "confluent",
    "grafanalabs",   # grafana.com/careers → greenhouse.io/grafanalabs (confirmed)
    "mongodb",       # mongodb.com/careers → uses Greenhouse
    "datadog",       # datadoghq.com/careers → uses Greenhouse
]

# Scraping Settings
SCRAPER_DELAY_SECONDS = float(os.getenv("SCRAPER_DELAY", "2.0"))
MAX_JOBS_PER_SOURCE = int(os.getenv("MAX_JOBS_PER_SOURCE", "50"))

# Discovery Schedule (cron format)
# Default: 9 AM daily
DISCOVERY_SCHEDULE_CRON = os.getenv("DISCOVERY_SCHEDULE", "0 9 * * *")

# Enable/Disable Automated Discovery
AUTO_DISCOVERY_ENABLED = os.getenv("AUTO_DISCOVERY_ENABLED", "false").lower() == "true"

# Database Path
DB_PATH = os.getenv("DB_PATH", "database/job_tracker.db")
