import logging
from typing import List, Dict, Any
from datetime import datetime, timezone

from app.models.job import NormalizedJob
from app.services.normalization import (
    normalize_whitespace,
    normalize_date,
    normalize_location,
    strip_html_tags
)

logger = logging.getLogger("jobflux.parser")

class ParsingError(Exception):
    """Raised when payload structure is invalid or unparseable."""
    pass

def parse_jobicy_payload(payload: Any, source_name: str = "jobicy") -> List[NormalizedJob]:
    """
    Parses Jobicy API v2 payload.
    Expected payload schema:
    {
       "success": true,
       "jobCount": int,
       "jobs": [
           {
               "id": 145717,
               "url": "...",
               "jobTitle": "...",
               "companyName": "...",
               "jobGeo": "...",
               "jobDescription": "...",
               "pubDate": "...",
               "salaryMin": 80000,
               "salaryMax": 120000,
               "salaryCurrency": "USD",
               "salaryPeriod": "yearly",
               "jobType": ["Full-Time"],
               "jobIndustry": ["Category"]
           }
       ]
    }
    """
    if not isinstance(payload, dict):
        raise ParsingError(f"[{source_name}] Invalid payload type: expected JSON dict, got {type(payload).__name__}")

    if "jobs" not in payload:
        raise ParsingError(f"[{source_name}] Malformed response: missing root 'jobs' field in response payload")

    raw_jobs = payload.get("jobs")
    if not isinstance(raw_jobs, list):
        raise ParsingError(f"[{source_name}] Malformed response: 'jobs' field is not a list")

    parsed_jobs: List[NormalizedJob] = []

    for index, raw in enumerate(raw_jobs):
        if not isinstance(raw, dict):
            logger.warning(f"[{source_name}] Skipping job record #{index}: record is not a dictionary")
            continue

        raw_id = raw.get("id")
        title = raw.get("jobTitle") or raw.get("title")
        company = raw.get("companyName") or raw.get("company")
        job_url = raw.get("url") or raw.get("job_url")

        # Required field validation
        missing_fields = []
        if raw_id is None or str(raw_id).strip() == "":
            missing_fields.append("id")
        if not title or not str(title).strip():
            missing_fields.append("title/jobTitle")
        if not company or not str(company).strip():
            missing_fields.append("company/companyName")
        if not job_url or not str(job_url).strip():
            missing_fields.append("url")

        if missing_fields:
            logger.warning(
                f"[{source_name}] Skipping malformed job record #{index} (id={raw_id}): "
                f"missing required fields: {', '.join(missing_fields)}"
            )
            continue

        # Extract extra fields
        location_raw = raw.get("jobGeo") or raw.get("location") or "Remote"
        description_raw = raw.get("jobDescription") or raw.get("description") or ""
        pub_date_raw = raw.get("pubDate") or raw.get("publication_date")

        job_types = raw.get("jobType")
        job_type_str = None
        if isinstance(job_types, list) and job_types:
            job_type_str = ", ".join(str(t) for t in job_types)
        elif isinstance(job_types, str):
            job_type_str = job_types

        industries = raw.get("jobIndustry")
        industry_str = None
        if isinstance(industries, list) and industries:
            industry_str = ", ".join(str(i) for i in industries)
        elif isinstance(industries, str):
            industry_str = industries

        try:
            salary_min = float(raw["salaryMin"]) if raw.get("salaryMin") is not None else None
        except (ValueError, TypeError):
            salary_min = None

        try:
            salary_max = float(raw["salaryMax"]) if raw.get("salaryMax") is not None else None
        except (ValueError, TypeError):
            salary_max = None

        normalized = NormalizedJob(
            external_id=str(raw_id),
            source=source_name,
            title=normalize_whitespace(title),
            company=normalize_whitespace(company),
            location=normalize_location(location_raw),
            description=normalize_whitespace(description_raw),
            job_url=str(job_url).strip(),
            published_at=normalize_date(pub_date_raw),
            scraped_at=datetime.now(timezone.utc).replace(tzinfo=None),
            salary_min=salary_min,
            salary_max=salary_max,
            salary_currency=str(raw.get("salaryCurrency")).upper() if raw.get("salaryCurrency") else None,
            salary_period=normalize_whitespace(raw.get("salaryPeriod")) if raw.get("salaryPeriod") else None,
            job_type=normalize_whitespace(job_type_str) if job_type_str else None,
            industry=normalize_whitespace(industry_str) if industry_str else None
        )
        parsed_jobs.append(normalized)

    logger.info(f"[{source_name}] Successfully parsed {len(parsed_jobs)} valid jobs out of {len(raw_jobs)} raw records")
    return parsed_jobs


def parse_remotive_payload(payload: Any, source_name: str = "remotive") -> List[NormalizedJob]:
    """
    Parses Remotive API payload (Fallback source).
    """
    if not isinstance(payload, dict):
        raise ParsingError(f"[{source_name}] Invalid payload type: expected JSON dict")

    if "jobs" not in payload:
        raise ParsingError(f"[{source_name}] Malformed response: missing root 'jobs' field")

    raw_jobs = payload.get("jobs")
    if not isinstance(raw_jobs, list):
        raise ParsingError(f"[{source_name}] Malformed response: 'jobs' field is not a list")

    parsed_jobs: List[NormalizedJob] = []

    for raw in raw_jobs:
        if not isinstance(raw, dict):
            continue

        raw_id = raw.get("id")
        title = raw.get("title")
        company = raw.get("company_name")
        job_url = raw.get("url")

        if not raw_id or not title or not company or not job_url:
            continue

        normalized = NormalizedJob(
            external_id=str(raw_id),
            source=source_name,
            title=normalize_whitespace(title),
            company=normalize_whitespace(company),
            location=normalize_location(raw.get("candidate_required_location")),
            description=normalize_whitespace(raw.get("description", "")),
            job_url=str(job_url).strip(),
            published_at=normalize_date(raw.get("publication_date")),
            scraped_at=datetime.now(timezone.utc).replace(tzinfo=None),
            salary_min=None,
            salary_max=None,
            salary_currency=None,
            salary_period=None,
            job_type=normalize_whitespace(raw.get("job_type")),
            industry=normalize_whitespace(raw.get("category"))
        )
        parsed_jobs.append(normalized)

    return parsed_jobs


def parse_greenhouse_payload(payload: Any, source_name: str = "greenhouse") -> List[NormalizedJob]:
    """
    Parses Greenhouse public Job Board API payload.
    Expected top-level schema: { "jobs": [...], "meta": {"total": N} }
    Greenhouse job fields mapped:
      - `id` or `internal_job_id` -> external_id
      - `title` or `title` -> title
      - `company_name` -> company
      - `content` -> description (HTML)
      - `absolute_url` -> job_url
      - `first_published` or `updated_at` -> published_at
      - `location.name` -> location
    """
    if not isinstance(payload, dict):
        raise ParsingError(f"[{source_name}] Invalid payload type: expected JSON dict")

    raw_jobs = payload.get("jobs")
    if raw_jobs is None:
        raise ParsingError(f"[{source_name}] Malformed response: missing 'jobs' field")

    if not isinstance(raw_jobs, list):
        raise ParsingError(f"[{source_name}] Malformed response: 'jobs' field is not a list")

    parsed_jobs: List[NormalizedJob] = []

    for index, raw in enumerate(raw_jobs):
        if not isinstance(raw, dict):
            continue

        raw_id = raw.get("id") or raw.get("internal_job_id") or raw.get("requisition_id")
        title = raw.get("title")
        company = raw.get("company_name") or raw.get("company") or ""
        job_url = raw.get("absolute_url") or raw.get("apply_url")

        # Validate required fields
        if not raw_id or not title or not company or not job_url:
            # try more tolerant fallbacks: company_name sometimes missing, set to source_hostname
            if not company:
                company = raw.get("company_name") or "greenhouse"
            if not raw_id or not title or not job_url:
                logger.warning(f"[{source_name}] Skipping malformed job record #{index}: missing required fields")
                continue

        location_raw = None
        loc = raw.get("location")
        if isinstance(loc, dict):
            location_raw = loc.get("name")
        elif isinstance(loc, str):
            location_raw = loc

        description_raw = raw.get("content") or raw.get("description") or ""
        pub_date_raw = raw.get("first_published") or raw.get("updated_at") or raw.get("first_published_at")

        normalized = NormalizedJob(
            external_id=str(raw_id),
            source=source_name,
            title=normalize_whitespace(title),
            company=normalize_whitespace(company),
            location=normalize_location(location_raw),
            description=normalize_whitespace(strip_html_tags(description_raw)),
            job_url=str(job_url).strip(),
            published_at=normalize_date(pub_date_raw),
            scraped_at=datetime.now(timezone.utc).replace(tzinfo=None),
            salary_min=None,
            salary_max=None,
            salary_currency=None,
            salary_period=None,
            job_type=None,
            industry=None
        )
        parsed_jobs.append(normalized)

    logger.info(f"[{source_name}] Successfully parsed {len(parsed_jobs)} valid jobs out of {len(raw_jobs)} raw records")
    return parsed_jobs
