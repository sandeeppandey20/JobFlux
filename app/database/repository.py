from datetime import datetime, timedelta, timezone
from typing import Optional, List, Tuple
from sqlalchemy import or_, func, desc
from sqlalchemy.orm import Session

from app.database.models import JobModel, IngestionRunModel, SourceHealthModel, utcnow
from app.models.job import NormalizedJob

def get_existing_job(db: Session, source: str, external_id: str) -> Optional[JobModel]:
    """Finds an existing job by source and external_id."""
    return db.query(JobModel).filter(
        JobModel.source == source,
        JobModel.external_id == str(external_id)
    ).first()

def upsert_job(db: Session, job_data: NormalizedJob) -> Tuple[JobModel, bool]:
    """
    Inserts a new job or updates an existing job if changed.
    Returns (job_model, is_new).
    """
    existing = get_existing_job(db, job_data.source, job_data.external_id)
    
    if existing:
        # Update existing record fields
        existing.title = job_data.title
        existing.company = job_data.company
        existing.location = job_data.location
        existing.description = job_data.description
        existing.job_url = job_data.job_url
        if job_data.published_at:
            existing.published_at = job_data.published_at
        existing.scraped_at = job_data.scraped_at
        existing.salary_min = job_data.salary_min
        existing.salary_max = job_data.salary_max
        existing.salary_currency = job_data.salary_currency
        existing.salary_period = job_data.salary_period
        existing.job_type = job_data.job_type
        existing.industry = job_data.industry
        existing.updated_at = utcnow()
        db.commit()
        db.refresh(existing)
        return existing, False
    else:
        new_job = JobModel(
            external_id=str(job_data.external_id),
            source=job_data.source,
            title=job_data.title,
            company=job_data.company,
            location=job_data.location,
            description=job_data.description,
            job_url=job_data.job_url,
            published_at=job_data.published_at,
            scraped_at=job_data.scraped_at,
            salary_min=job_data.salary_min,
            salary_max=job_data.salary_max,
            salary_currency=job_data.salary_currency,
            salary_period=job_data.salary_period,
            job_type=job_data.job_type,
            industry=job_data.industry,
            created_at=utcnow(),
            updated_at=utcnow()
        )
        db.add(new_job)
        db.commit()
        db.refresh(new_job)
        return new_job, True

def list_jobs(
    db: Session,
    search: Optional[str] = None,
    location: Optional[str] = None,
    source: Optional[str] = None,
    page: int = 1,
    limit: int = 20
) -> Tuple[List[JobModel], int]:
    """Filters, searches, and paginates job listings."""
    query = db.query(JobModel)

    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                JobModel.title.ilike(term),
                JobModel.company.ilike(term),
                JobModel.description.ilike(term)
            )
        )

    if location and location.strip():
        loc_term = f"%{location.strip()}%"
        query = query.filter(JobModel.location.ilike(loc_term))

    if source and source.strip():
        query = query.filter(JobModel.source.ilike(source.strip()))

    total_count = query.count()
    
    offset = (max(1, page) - 1) * max(1, limit)
    jobs = query.order_by(desc(JobModel.created_at)).offset(offset).limit(limit).all()

    return jobs, total_count

def get_job_by_id(db: Session, job_id: int) -> Optional[JobModel]:
    """Finds a job by internal database ID."""
    return db.query(JobModel).filter(JobModel.id == job_id).first()

def record_ingestion_run(
    db: Session,
    source: str,
    started_at: datetime,
    finished_at: datetime,
    status: str,
    jobs_found: int,
    jobs_inserted: int,
    jobs_updated: int,
    jobs_skipped: int,
    error_message: Optional[str] = None
) -> IngestionRunModel:
    """Records an ingestion run execution result."""
    run = IngestionRunModel(
        source=source,
        started_at=started_at,
        finished_at=finished_at,
        status=status,
        jobs_found=jobs_found,
        jobs_inserted=jobs_inserted,
        jobs_updated=jobs_updated,
        jobs_skipped=jobs_skipped,
        error_message=error_message
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    return run

def get_source_health(db: Session, source: str) -> SourceHealthModel:
    """Retrieves or creates source health record."""
    health = db.query(SourceHealthModel).filter(SourceHealthModel.source == source).first()
    if not health:
        health = SourceHealthModel(
            source=source,
            status="HEALTHY",
            consecutive_failures=0,
            updated_at=utcnow()
        )
        db.add(health)
        db.commit()
        db.refresh(health)
    return health

def update_source_health(
    db: Session,
    source: str,
    success: bool,
    error_message: Optional[str] = None,
    jobs_count: int = 0
) -> SourceHealthModel:
    """Updates health stats based on run success/failure."""
    health = get_source_health(db, source)
    now = utcnow()

    if success:
        health.status = "HEALTHY"
        health.last_success = now
        health.consecutive_failures = 0
        health.last_error = None
        health.jobs_in_last_run = jobs_count
    else:
        health.consecutive_failures += 1
        health.last_failure = now
        health.last_error = error_message
        
        # State transitions
        if health.consecutive_failures >= 3:
            health.status = "FAILED"
        else:
            health.status = "DEGRADED"

    health.updated_at = now
    db.commit()
    db.refresh(health)
    return health

def get_all_source_health(db: Session) -> List[SourceHealthModel]:
    """Retrieves all source health records."""
    return db.query(SourceHealthModel).all()

def get_system_stats(db: Session) -> dict:
    """Computes system-wide aggregate stats."""
    total_jobs = db.query(func.count(JobModel.id)).scalar() or 0
    
    # Jobs created today (UTC)
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=None)
    new_today = db.query(func.count(JobModel.id)).filter(JobModel.created_at >= today_start).scalar() or 0

    last_run = db.query(IngestionRunModel).order_by(desc(IngestionRunModel.finished_at)).first()
    last_sync = last_run.finished_at if last_run else None

    sources_health = get_all_source_health(db)
    
    overall_health = "HEALTHY"
    if any(h.status == "FAILED" for h in sources_health):
        overall_health = "FAILED"
    elif any(h.status == "DEGRADED" for h in sources_health):
        overall_health = "DEGRADED"

    return {
        "total_jobs": total_jobs,
        "new_today": new_today,
        "last_sync": last_sync,
        "health_status": overall_health,
        "sources_health": sources_health
    }
