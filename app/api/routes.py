import logging
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
import os

from app.database.connection import get_db
from app.database import repository
from app.models.job import JobResponse, IngestionResult, SourceHealthResponse, SystemStats
from app.ingestion.source import JobicySource, RemotiveSource, MockSource, GreenhouseSource
from app.ingestion.pipeline import IngestionPipeline

logger = logging.getLogger("jobflux.routes")

router = APIRouter()
templates = Jinja2Templates(directory=os.path.join(os.path.dirname(__file__), "..", "templates"))

@router.get("/", response_class=HTMLResponse)
def get_dashboard(request: Request):
    """Renders the main JobFlux Web Dashboard."""
    return templates.TemplateResponse(request, "index.html")

@router.get("/api/jobs")
def get_jobs(
    search: Optional[str] = Query(None, description="Search keyword in title, company, or description"),
    location: Optional[str] = Query(None, description="Filter by location e.g. USA, Canada, Remote"),
    source: Optional[str] = Query(None, description="Filter by source e.g. greenhouse"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    db: Session = Depends(get_db)
):
    """Retrieves paginated, searchable, and filtered job listings."""
    jobs, total_count = repository.list_jobs(
        db, search=search, location=location, source=source, page=page, limit=limit
    )
    job_responses = [JobResponse.model_validate(j) for j in jobs]
    return {
        "page": page,
        "limit": limit,
        "total": total_count,
        "total_pages": (total_count + limit - 1) // limit if total_count > 0 else 1,
        "jobs": job_responses
    }

@router.get("/api/jobs/{id}", response_model=JobResponse)
def get_job_detail(id: int, db: Session = Depends(get_db)):
    """Retrieves a single job listing by ID."""
    job = repository.get_job_by_id(db, id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job with ID {id} not found")
    return JobResponse.model_validate(job)

@router.get("/api/stats", response_model=SystemStats)
def get_stats(db: Session = Depends(get_db)):
    """Returns aggregate application and database statistics."""
    from app.services.health import HealthService
    return HealthService(db).get_system_stats()

@router.get("/api/health")
def get_health(db: Session = Depends(get_db)):
    """System health check endpoint for monitoring/load balancers."""
    from app.services.health import HealthService
    stats = HealthService(db).get_system_stats()
    return {
        "status": stats.health_status,
        "timestamp": stats.last_sync,
        "total_jobs": stats.total_jobs
    }

@router.get("/api/source-health", response_model=List[SourceHealthResponse])
def get_source_health(db: Session = Depends(get_db)):
    """Returns health status breakdown across all job sources."""
    from app.services.health import HealthService
    return HealthService(db).get_all_health()

@router.post("/api/ingest", response_model=IngestionResult)
def trigger_ingestion(
    source_type: str = Query("greenhouse", description="Source to ingest: greenhouse, jobicy, remotive, mock_success, mock_429, mock_500, mock_timeout, mock_empty, mock_malformed"),
    db: Session = Depends(get_db)
):
    """Triggers an ingestion pipeline run manually."""
    source_type_clean = source_type.lower().strip()
    
    if source_type_clean == "jobicy":
        adapter = JobicySource()
    elif source_type_clean == "greenhouse":
        adapter = GreenhouseSource()
    elif source_type_clean == "remotive":
        adapter = RemotiveSource()
    elif source_type_clean.startswith("mock_"):
        mode = source_type_clean.replace("mock_", "").upper()
        adapter = MockSource(mode=mode)
    else:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown source_type '{source_type}'. Supported values: greenhouse, jobicy, remotive, mock_success, mock_429, mock_500, mock_timeout, mock_empty, mock_malformed"
        )

    pipeline = IngestionPipeline(db=db, source_adapter=adapter)
    result = pipeline.run()
    return result
