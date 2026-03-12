# Job Applications Tracker

A local-first job application tracker with AI-powered resume and cover letter generation.

Built for senior DevOps / Cloud Architect job searches. The philosophy: 3-5 quality applications per day beats 100 blind shots.

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React + Vite + Tailwind CSS |
| Backend | Python FastAPI (uvicorn) |
| Database | SQLite |
| AI | OpenRouter / Anthropic / Gemini (switchable) |

---

## Features

- **Job Discovery** — multi-source scraping (Remotive, Adzuna, AI search) with deduplication
- **Job Lifecycle** — full status flow from new listing → applied → offer/rejected
- **AI Generation** — tailored resume + cover letter per job using your base resume
- **Humanization Rules** — baked-in filter blocks AI-sounding language (no "leverage", "synergy", etc.)
- **Multi-provider AI** — switch between OpenRouter, Anthropic, Gemini from the UI
- **Per-job folders** — auto-scaffolded application folder with DOCX output

---

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- API keys (see `.env.example`)

### Setup

```bash
# Clone and enter the repo
git clone https://github.com/your-username/job-applications-tracker.git
cd job-applications-tracker

# Copy and fill in your environment variables
cp .env.example .env
# Edit .env with your API keys

# Install Python dependencies
pip install -r requirements.txt

# Install frontend dependencies
cd portal && npm install && cd ..
```

### Run

```bash
# Start both API and portal concurrently
./start.sh
```

- **API:** http://localhost:8000
- **Portal:** http://localhost:5173

Or start individually:

```bash
# API only
python3 api/main.py

# Portal only
cd portal && npm run dev
```

---

## Environment Variables

Copy `.env.example` to `.env` and fill in:

```bash
# Adzuna job search API (free tier available at developer.adzuna.com)
ADZUNA_APP_ID=your_adzuna_app_id_here
ADZUNA_APP_KEY=your_adzuna_app_key_here

# Gemini for AI-powered job search
GEMINI_API_KEY=your_gemini_api_key_here

# AI provider for resume/cover letter generation
AI_PROVIDER=openrouter
OPENROUTER_API_KEY=your_openrouter_key_here
AI_MODEL=meta-llama/llama-3.1-8b-instruct
```

---

## Project Structure

```
job-applications-tracker/
├── portal/src/           React frontend
├── api/main.py           FastAPI backend (all endpoints)
├── api/providers/        Multi-provider AI registry
├── job_discovery/        Multi-source job scraping
├── database/schema.sql   SQLite schema (canonical)
├── base_resume/          Your base resume (not tracked in git)
├── applications/         Per-job folders (not tracked in git)
├── knowledge_base/       Skills matrix, gaps, learning plan
└── templates/            Outreach + interview templates
```

---

## Stopping

```bash
# If started with ./start.sh, press Ctrl+C
# Or kill processes manually:
pkill -f "uvicorn api.main:app"
pkill -f "npm run dev"
```

---

## Status

Local prototype — not production-ready. No auth, no deployment, no tests.

Roadmap priorities:
1. Fit/relevance AI scoring
2. UI overhaul (dark theme, Syne/DM Mono fonts, score rings)
3. SQLite → Supabase PostgreSQL
4. Cloud storage for application folders
