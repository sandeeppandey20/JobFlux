import logging
from typing import Optional, List
from sqlalchemy.orm import Session

from app.database import repository
from app.models.job import SourceHealthResponse, SystemStats

logger = logging.getLogger("jobpulse.health")

class HealthService:
    """Service layer managing source health states and metric reporting."""

    def __init__(self, db: Session):
        self.db = db

    def mark_success(self, source: str, jobs_count: int) -> SourceHealthResponse:
        """Updates health status to HEALTHY upon successful ingestion."""
        updated = repository.update_source_health(
            self.db,
            source=source,
            success=True,
            jobs_count=jobs_count
        )
        logger.info(f"[{source}] Source health status set to HEALTHY (jobs={jobs_count})")
        return SourceHealthResponse.model_validate(updated)

    def mark_failure(self, source: str, error_message: str) -> SourceHealthResponse:
        """Updates health status to DEGRADED or FAILED upon ingestion failure."""
        updated = repository.update_source_health(
            self.db,
            source=source,
            success=False,
            error_message=error_message
        )
        logger.warning(
            f"[{source}] Source health set to {updated.status} "
            f"(consecutive_failures={updated.consecutive_failures}, error='{error_message}')"
        )
        return SourceHealthResponse.model_validate(updated)

    def get_source_health(self, source: str) -> SourceHealthResponse:
        health = repository.get_source_health(self.db, source)
        return SourceHealthResponse.model_validate(health)

    def get_all_health(self) -> List[SourceHealthResponse]:
        health_list = repository.get_all_source_health(self.db)
        return [SourceHealthResponse.model_validate(h) for h in health_list]

    def get_system_stats(self) -> SystemStats:
        raw_stats = repository.get_system_stats(self.db)
        sources_health = [SourceHealthResponse.model_validate(h) for h in raw_stats["sources_health"]]
        return SystemStats(
            total_jobs=raw_stats["total_jobs"],
            new_today=raw_stats["new_today"],
            last_sync=raw_stats["last_sync"],
            health_status=raw_stats["health_status"],
            sources_health=sources_health
        )
