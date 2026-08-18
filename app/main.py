import os
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.database.connection import init_db
from app.api.routes import router as api_router

# Configure structured application logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

logger = logging.getLogger("jobpulse.main")

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing database schema...")
    init_db()
    logger.info("JobPulse Application engine started successfully.")
    yield
    logger.info("JobPulse Application shutting down.")

app = FastAPI(
    title="JobPulse — Resilient Job Ingestion Platform",
    description="Production-style resilient scraper and ingestion engine for real-time job listings.",
    version="1.0.0",
    lifespan=lifespan
)

# Mount static files directory
static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

# Include API routes
app.include_router(api_router)
