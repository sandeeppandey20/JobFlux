import hashlib
from typing import Optional
from app.models.job import NormalizedJob

def generate_dedup_key(source: str, external_id: Optional[str] = None, job_url: Optional[str] = None) -> str:
    """
    Generates a deterministic deduplication identity key.
    Prefers source + external_id. Fallbacks to source + sha256(job_url).
    """
    source_clean = (source or "unknown").strip().lower()
    
    if external_id and str(external_id).strip():
        ext_clean = str(external_id).strip()
        return f"{source_clean}:{ext_clean}"
    
    if job_url and str(job_url).strip():
        url_clean = str(job_url).strip().lower().rstrip('/')
        url_hash = hashlib.sha256(url_clean.encode('utf-8')).hexdigest()[:16]
        return f"{source_clean}:url:{url_hash}"

    raise ValueError("Cannot generate deduplication key without external_id or job_url")

def is_duplicate(job_key: str, existing_keys: set[str]) -> bool:
    """Checks whether job deduplication key exists in set of active keys."""
    return job_key in existing_keys
