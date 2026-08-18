from app.services.deduplication import generate_dedup_key, is_duplicate

def test_generate_dedup_key_with_external_id():
    key = generate_dedup_key(source="jobicy", external_id="12345", job_url="https://example.com/job/12345")
    assert key == "jobicy:12345"

def test_generate_dedup_key_fallback_to_url_hash():
    key = generate_dedup_key(source="jobicy", external_id=None, job_url="https://example.com/job/dev")
    assert key.startswith("jobicy:url:")

def test_is_duplicate():
    existing = {"jobicy:101", "jobicy:102"}
    assert is_duplicate("jobicy:101", existing) is True
    assert is_duplicate("jobicy:999", existing) is False
