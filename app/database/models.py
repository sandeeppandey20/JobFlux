from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Text, Float, DateTime, UniqueConstraint, Index
)
from sqlalchemy.orm import declarative_base

Base = declarative_base()

def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)

class JobModel(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    external_id = Column(String(255), nullable=False)
    source = Column(String(100), nullable=False)
    title = Column(String(500), nullable=False)
    company = Column(String(255), nullable=False)
    location = Column(String(255), nullable=False, default="Remote")
    description = Column(Text, nullable=False, default="")
    job_url = Column(Text, nullable=False)
    published_at = Column(DateTime, nullable=True)
    scraped_at = Column(DateTime, nullable=False, default=utcnow)
    created_at = Column(DateTime, nullable=False, default=utcnow)
    updated_at = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)
    
    # Normalized extra metadata
    salary_min = Column(Float, nullable=True)
    salary_max = Column(Float, nullable=True)
    salary_currency = Column(String(50), nullable=True)
    salary_period = Column(String(50), nullable=True)
    job_type = Column(String(100), nullable=True)
    industry = Column(String(200), nullable=True)

    __table_args__ = (
        UniqueConstraint("source", "external_id", name="uq_source_external_id"),
        Index("idx_jobs_source", "source"),
        Index("idx_jobs_title", "title"),
        Index("idx_jobs_company", "company"),
        Index("idx_jobs_created_at", "created_at"),
    )

class IngestionRunModel(Base):
    __tablename__ = "ingestion_runs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source = Column(String(100), nullable=False)
    started_at = Column(DateTime, nullable=False, default=utcnow)
    finished_at = Column(DateTime, nullable=False, default=utcnow)
    status = Column(String(50), nullable=False)  # SUCCESS, DEGRADED, FAILED
    jobs_found = Column(Integer, nullable=False, default=0)
    jobs_inserted = Column(Integer, nullable=False, default=0)
    jobs_updated = Column(Integer, nullable=False, default=0)
    jobs_skipped = Column(Integer, nullable=False, default=0)
    error_message = Column(Text, nullable=True)

    __table_args__ = (
        Index("idx_ingestion_runs_source", "source"),
        Index("idx_ingestion_runs_started_at", "started_at"),
    )

class SourceHealthModel(Base):
    __tablename__ = "source_health"

    source = Column(String(100), primary_key=True)
    status = Column(String(50), nullable=False, default="HEALTHY")  # HEALTHY, DEGRADED, FAILED
    last_success = Column(DateTime, nullable=True)
    last_failure = Column(DateTime, nullable=True)
    consecutive_failures = Column(Integer, nullable=False, default=0)
    last_error = Column(Text, nullable=True)
    jobs_in_last_run = Column(Integer, nullable=False, default=0)
    updated_at = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)
