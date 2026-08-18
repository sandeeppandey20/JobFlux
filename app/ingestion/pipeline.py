import logging
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import Session

from app.ingestion.base import JobSource
from app.ingestion.retry import RateLimitError, SourceUnavailableError
from app.ingestion.parser import ParsingError
from app.database import repository
from app.services.health import HealthService
from app.models.job import IngestionResult, NormalizedJob

logger = logging.getLogger("jobpulse.pipeline")

class IngestionPipeline:
    """
    Core resilient ingestion pipeline orchestrator.
    Manages fetch -> parse -> validate -> normalize -> deduplicate -> db -> health pipeline execution.
    """

    def __init__(self, db: Session, source_adapter: JobSource):
        self.db = db
        self.adapter = source_adapter
        self.source_name = source_adapter.get_source_name()
        self.health_service = HealthService(db)

    def run(self) -> IngestionResult:
        """Executes the full end-to-end ingestion pipeline."""
        started_at = datetime.now(timezone.utc).replace(tzinfo=None)
        logger.info(f"=== Starting Ingestion Pipeline for source: {self.source_name} ===")

        jobs_found = 0
        jobs_inserted = 0
        jobs_updated = 0
        jobs_skipped = 0
        status = "SUCCESS"
        error_message: Optional[str] = None

        try:
            # 1. Fetch raw payload from HTTP source
            logger.info(f"[{self.source_name}] Step 1/5: Fetching payload...")
            raw_payload = self.adapter.fetch_raw_data()

            # 2. Parse raw payload into normalized job objects
            logger.info(f"[{self.source_name}] Step 2/5: Parsing payload...")
            normalized_jobs = self.adapter.parse_payload(raw_payload)
            jobs_found = len(normalized_jobs)

            # 3. Check for suspicious empty responses
            if jobs_found == 0:
                logger.warning(
                    f"[{self.source_name}] Warning: Ingestion returned 0 valid jobs. "
                    "Checking if payload was suspicious empty response..."
                )
                status = "DEGRADED"
                error_message = "Source returned 0 jobs (suspicious empty payload)"

            # 4. Deduplicate and Save/Update Database Records
            logger.info(f"[{self.source_name}] Step 3/5: Deduplicating and writing to database...")
            for job in normalized_jobs:
                try:
                    job_model, is_new = repository.upsert_job(self.db, job)
                    if is_new:
                        jobs_inserted += 1
                    else:
                        jobs_updated += 1
                except Exception as db_exc:
                    logger.error(f"[{self.source_name}] Database error saving job {job.external_id}: {db_exc}")
                    jobs_skipped += 1

            logger.info(
                f"[{self.source_name}] Step 4/5: Database write summary — "
                f"Inserted: {jobs_inserted}, Updated: {jobs_updated}, Skipped: {jobs_skipped}"
            )

            # 5. Update Source Health state
            logger.info(f"[{self.source_name}] Step 5/5: Updating source health...")
            if status == "SUCCESS":
                self.health_service.mark_success(self.source_name, jobs_count=jobs_found)
            else:
                self.health_service.mark_failure(self.source_name, error_message or "Degraded run")

        except (RateLimitError, SourceUnavailableError, ParsingError) as pipeline_err:
            status = "FAILED"
            error_message = str(pipeline_err)
            logger.error(f"[{self.source_name}] Pipeline failure: {error_message}")
            self.health_service.mark_failure(self.source_name, error_message)

        except Exception as unhandled_err:
            status = "FAILED"
            error_message = f"Unhandled pipeline exception: {unhandled_err}"
            logger.critical(f"[{self.source_name}] Critical pipeline error: {error_message}", exc_info=True)
            self.health_service.mark_failure(self.source_name, error_message)

        finished_at = datetime.now(timezone.utc).replace(tzinfo=None)

        # Record ingestion run history in database
        run_record = repository.record_ingestion_run(
            db=self.db,
            source=self.source_name,
            started_at=started_at,
            finished_at=finished_at,
            status=status,
            jobs_found=jobs_found,
            jobs_inserted=jobs_inserted,
            jobs_updated=jobs_updated,
            jobs_skipped=jobs_skipped,
            error_message=error_message
        )

        logger.info(
            f"=== Completed Ingestion Pipeline for {self.source_name} "
            f"(run_id={run_record.id}, status={status}, found={jobs_found}) ==="
        )

        return IngestionResult(
            run_id=run_record.id,
            source=self.source_name,
            started_at=started_at,
            finished_at=finished_at,
            status=status,
            jobs_found=jobs_found,
            jobs_inserted=jobs_inserted,
            jobs_updated=jobs_updated,
            jobs_skipped=jobs_skipped,
            error_message=error_message
        )
