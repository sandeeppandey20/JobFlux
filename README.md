# JobFlux — Resilient Job Ingestion System

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green.svg)](https://fastapi.tiangolo.com/)
[![Tests](https://img.shields.io/badge/Tests-22%20Passed-brightgreen.svg)]()
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

JobFlux is a production-style, highly resilient job ingestion engine and monitoring platform built in Python. Designed for technical assessment contexts, it demonstrates robust ingestion, parsing, normalization, validation, deduplication, retry/backoff handling, rate-limit tolerance, source health tracking, and fallback architecture—using low-risk public APIs without bypassing authentication or terms of service.

---

## 🏗 System Architecture

```
                      ┌─────────────────────────────────────────┐
                      │    Public Sources / Mock Sandbox       │
                      │  (Greenhouse public boards, MockSource)  │
                      └────────────────────┬────────────────────┘
                                           │ HTTP (HTTPX + Retries)
                                           ▼
                      ┌─────────────────────────────────────────┐
                      │           JobSource Adapter             │
                      │  (Generic Abstraction / Fallback Layer) │
                      └────────────────────┬────────────────────┘
                                           │ Raw Payload
                                           ▼
                      ┌─────────────────────────────────────────┐
                      │          Parser & Normalizer            │
                      │ (Validation, Whitespace, Dates, HTML)   │
                      └────────────────────┬────────────────────┘
                                           │ NormalizedJob Objects
                                           ▼
                      ┌─────────────────────────────────────────┐
                      │         Ingestion Pipeline              │
                      │  - Identity Key Deduplication           │
                      │  - Transactional Database Storage       │
                      │  - Source Health Tracking               │
                      └────────────────────┬────────────────────┘
                                           │
                    ┌──────────────────────┴──────────────────────┐
                    ▼                                             ▼
       ┌─────────────────────────┐                   ┌─────────────────────────┐
       │   SQLAlchemy ORM DB     │                   │  FastAPI REST API       │
       │ (SQLite / PostgreSQL)   │ ◄─────────────────┤  - /api/jobs            │
       └─────────────────────────┘                   │  - /api/stats           │
                                                     │  - /api/source-health   │
                                                     │  - /api/ingest          │
                                                     └────────────┬────────────┘
                                                                  │
                                                                  ▼
                                                     ┌─────────────────────────┐
                                                     │   Dashboard Interface   │
                                                     │ (HTML5 / CSS3 / JS UI)  │
                                                     └─────────────────────────┘
```

---

## ✨ Key Features

1. **Compliant Data Ingestion**: Consumes public remote job board APIs (Greenhouse public boards primary) with clean User-Agent identification (`JobFlux/1.0`) and rate awareness.
2. **Robust Parsing & Validation**: Converts raw JSON structures into validated Pydantic models. Rejects malformed records cleanly without breaking the batch.
3. **Data Normalization**: Strips HTML tags, collapses redundant whitespace, normalizes dates into UTC datetimes, and standardizes location strings.
4. **Deterministic Deduplication**: Prevents duplicate listings using a composite identity strategy (`source + external_id`), falling back to canonical URL hashing.
5. **Retry & Backoff**: Exponential backoff with configurable max retries. Explicitly respects HTTP `Retry-After` headers on 429 Rate Limit responses.
6. **Resilience & Degraded State Handling**: Prevents silent failure (never reports 0 jobs when parsing/fetching failed). Tracks `HEALTHY`, `DEGRADED`, and `FAILED` source health states.
7. **Sandbox Failure Testing**: Includes built-in `MockSource` capable of simulating HTTP 429 rate limits, HTTP 500 server errors, connection timeouts, malformed HTML, and empty payloads on-demand via dashboard/API.
8. **Modern Dashboard**: Polished dark-mode web interface with real-time statistics, multi-field search, location/source filters, source health monitor, and manual trigger controls.

---

## 🛠 Technology Stack

- **Backend**: Python 3.11+, FastAPI, HTTPX, Pydantic v2, SQLAlchemy 2.0
- **Database**: SQLite (Local Development & Testing), PostgreSQL / Neon DB (Production)

### Database & Migrations

Local development uses SQLite by default. To run production with PostgreSQL, set the `DATABASE_URL` environment variable to a valid Postgres connection string. Alembic is included for schema migrations.

Example `.env` entries:

```env
# Local (default)
DATABASE_URL=sqlite:///./jobflux.db

# Production (example - DO NOT COMMIT CREDENTIALS)
# DATABASE_URL=postgresql://user:password@host:5432/jobflux?sslmode=require
```

Migration steps (production):

1. Install dependencies: `pip install -r requirements.txt` (includes `alembic` and `psycopg[binary]`).
2. Ensure `DATABASE_URL` is set for the production Postgres instance.
3. Run Alembic upgrade: `alembic upgrade head` (this will apply the initial migration creating `jobs`, `ingestion_runs`, `source_health`).

For Render: ensure the managed DB provides a `DATABASE_URL` env var; `render.yaml` can map a managed database to `DATABASE_URL`.
- **Templating & Frontend**: HTML5, Vanilla CSS3 (Dark mode glassmorphism), JavaScript (Async Fetch API), Jinja2
- **Testing**: Pytest, Pytest-Asyncio, HTTPX Mocking
- **Server**: Uvicorn / Gunicorn

---

## 📂 Project Structure

```
JobFlux/
├── app/
│   ├── __init__.py
│   ├── main.py               # FastAPI application entry point & lifespan
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes.py         # REST API endpoints & HTML template routes
│   ├── ingestion/
│   │   ├── __init__.py
│   │   ├── base.py           # Abstract JobSource interface
│   │   ├── source.py         # GreenhouseSource, RemotiveSource, MockSource adapters
│   │   ├── parser.py         # Job payload parsing & validation
│   │   ├── retry.py          # Exponential backoff & rate limit handler
│   │   └── pipeline.py       # End-to-end ingestion pipeline orchestrator
│   ├── models/
│   │   ├── __init__.py
│   │   └── job.py            # Pydantic schemas (NormalizedJob, JobResponse, etc.)
│   ├── database/
│   │   ├── __init__.py
│   │   ├── connection.py     # SQLAlchemy engine & session dependency
│   │   ├── models.py         # DB ORM models (jobs, ingestion_runs, source_health)
│   │   └── repository.py     # Database CRUD & stats queries
│   ├── services/
│   │   ├── __init__.py
│   │   ├── normalization.py  # Whitespace, date, and location normalizers
│   │   ├── deduplication.py  # Deduplication identity key generator
│   │   └── health.py         # Source health service & aggregate metrics
│   ├── templates/
│   │   └── index.html        # Main dashboard HTML template
│   └── static/
│       ├── style.css         # Dashboard CSS design system
│       └── app.js            # Dashboard interactive JavaScript
├── tests/
│   ├── __init__.py
│   ├── conftest.py           # Pytest fixtures (in-memory DB, StaticPool)
│   ├── test_parser.py        # Parser unit tests
│   ├── test_normalization.py # Normalization unit tests
│   ├── test_deduplication.py # Deduplication unit tests
│   ├── test_retry.py          # Retry & 429 handler tests
│   ├── test_pipeline.py      # Pipeline integration tests
│   └── test_api.py           # FastAPI REST API tests
├── scripts/
│   └── run_ingestion.py      # Standalone CLI runner script
├── .env.example
├── .gitignore
├── requirements.txt
├── render.yaml               # Render deployment manifest
├── DECISIONS.md              # Architectural decisions & trade-offs
└── README.md
```

---

## ⚡ Quick Start & Setup

### 1. Prerequisites
- Python 3.11 or higher installed on your system.

### 2. Virtual Environment Setup
```bash
# Clone or navigate to project directory
cd JobFlux

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
.\venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Environment Variables
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
Default `.env` configuration:
```env
DATABASE_URL=sqlite:///./jobflux.db
# GREENHOUSE_BOARD_TOKEN=dropbox
APP_ENV=development
LOG_LEVEL=INFO
```

---

## 🚀 Running the Application

### Start Web Application & Dashboard
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
Open your browser at: **`http://localhost:8000`**

### Run Ingestion via CLI Script
```bash
# Ingest live jobs from Greenhouse (Dropbox demo):
python scripts/run_ingestion.py --source greenhouse

# Test resilience with sandbox mock failure modes:
python scripts/run_ingestion.py --source mock_429
python scripts/run_ingestion.py --source mock_500
```

---

## 🧪 Running Automated Tests

Run the full pytest suite (unit + integration tests):
```bash
pytest tests/ -v
```
Expected output:
```text
============================= 22 passed in 0.40s ==============================
```

---

## 📡 REST API Documentation

| Method | Endpoint | Description | Query Parameters |
|--------|----------|-------------|------------------|
| `GET` | `/` | Web Dashboard UI | N/A |
| `GET` | `/api/jobs` | List jobs with search & filters | `search`, `location`, `source`, `page`, `limit` |
| `GET` | `/api/jobs/{id}` | Get single job details | N/A |
| `GET` | `/api/stats` | Get aggregate system statistics | N/A |
| `GET` | `/api/health` | Health check endpoint | N/A |
| `GET` | `/api/source-health` | Detailed health status per source | N/A |
| `POST` | `/api/ingest` | Trigger pipeline ingestion | `source_type` (`greenhouse`, `jobicy`, `remotive`, `mock_429`, etc.) |

---

## 🛡 Security & Access Boundary Compliance

This project strictly adheres to low-risk, permitted data ingestion guidelines:
- **No Private Credentials**: Relies exclusively on unauthenticated public APIs.
- **No CAPTCHA / Auth Bypassing**: Respects server restrictions and HTTP status codes.
- **Fair Use & Attribution**: Preserves direct canonical links to job postings on original platforms.
- **Environment Protection**: `.env` and local `.db` files are strictly `.gitignore`d. Secrets are never hardcoded.

---

## 🚀 Production Deployment Instructions (Render + Neon PostgreSQL)

### Step 1: Neon PostgreSQL Database Setup
1. Sign up/log in at [Neon.tech](https://neon.tech).
2. Create a new PostgreSQL project named `jobflux-db`.
3. Copy the database connection URI (e.g. `postgresql://user:password@ep-xyz.neon.tech/jobflux?sslmode=require`).

### Step 2: Render Web Service Deployment
1. Sign up/log in at [Render.com](https://render.com).
2. Click **New +** -> **Web Service**.
3. Connect your GitHub repository containing the `JobFlux` code.
4. Set configuration parameters:
   - **Environment**: `Python 3`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app.main:app -w 2 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:$PORT`
5. Add Environment Variables under **Environment**:
   - `DATABASE_URL` = *(Your Neon PostgreSQL connection string)*
   - `GREENHOUSE_BOARD_TOKEN` = `dropbox` (or set `GREENHOUSE_API_URL`)
   - `APP_ENV` = `production`
6. Click **Deploy Web Service**.
7. Once deployed, open the live Render URL. Tables will be initialized automatically on startup!
