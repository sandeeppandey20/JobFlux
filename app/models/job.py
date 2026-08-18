from datetime import datetime
from typing import Optional, List, Any, Dict
from pydantic import BaseModel, Field, HttpUrl, ConfigDict

class NormalizedJob(BaseModel):
    """Normalized job data structure across all sources."""
    model_config = ConfigDict(from_attributes=True)

    external_id: str = Field(..., description="Unique ID from the source system")
    source: str = Field(..., description="Source identifier e.g. jobicy, remotive, mock")
    title: str = Field(..., description="Job title")
    company: str = Field(..., description="Company or organization name")
    location: str = Field("Remote", description="Job location or remote status")
    description: str = Field("", description="Full HTML/text job description")
    job_url: str = Field(..., description="Canonical link to original job posting")
    published_at: Optional[datetime] = Field(None, description="Job publication timestamp")
    scraped_at: datetime = Field(default_factory=datetime.utcnow, description="Timestamp when scraped")
    salary_min: Optional[float] = Field(None, description="Minimum salary if specified")
    salary_max: Optional[float] = Field(None, description="Maximum salary if specified")
    salary_currency: Optional[str] = Field(None, description="Salary currency code (e.g., USD)")
    salary_period: Optional[str] = Field(None, description="Salary period e.g. yearly, hourly")
    job_type: Optional[str] = Field(None, description="Full-Time, Contract, Part-Time etc.")
    industry: Optional[str] = Field(None, description="Job category or industry")

class JobResponse(BaseModel):
    """API response model for job listing."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    external_id: str
    source: str
    title: str
    company: str
    location: str
    description: str
    job_url: str
    published_at: Optional[datetime]
    scraped_at: datetime
    created_at: datetime
    updated_at: datetime
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    salary_currency: Optional[str] = None
    salary_period: Optional[str] = None
    job_type: Optional[str] = None
    industry: Optional[str] = None

class IngestionResult(BaseModel):
    """Summary result returned after an ingestion run."""
    run_id: int
    source: str
    started_at: datetime
    finished_at: datetime
    status: str  # SUCCESS, DEGRADED, FAILED
    jobs_found: int
    jobs_inserted: int
    jobs_updated: int
    jobs_skipped: int
    error_message: Optional[str] = None

class SourceHealthResponse(BaseModel):
    """Source health status summary."""
    model_config = ConfigDict(from_attributes=True)

    source: str
    status: str  # HEALTHY, DEGRADED, FAILED
    last_success: Optional[datetime] = None
    last_failure: Optional[datetime] = None
    consecutive_failures: int = 0
    last_error: Optional[str] = None
    jobs_in_last_run: int = 0

class SystemStats(BaseModel):
    """Aggregate dashboard statistics."""
    total_jobs: int
    new_today: int
    last_sync: Optional[datetime] = None
    health_status: str
    sources_health: List[SourceHealthResponse]
