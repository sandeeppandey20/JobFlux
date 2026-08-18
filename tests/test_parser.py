import pytest
from app.ingestion.parser import parse_jobicy_payload, ParsingError

def test_parse_jobicy_valid_payload():
    payload = {
        "success": True,
        "jobCount": 1,
        "jobs": [
            {
                "id": 101,
                "url": "https://example.com/job/101",
                "jobTitle": "  Senior Backend Engineer  ",
                "companyName": "  Acme Tech  ",
                "jobGeo": "  USA, Remote  ",
                "jobDescription": "<p>Work on Python microservices.</p>",
                "pubDate": "2026-08-18T10:00:00+00:00",
                "salaryMin": 120000,
                "salaryMax": 150000,
                "salaryCurrency": "usd",
                "salaryPeriod": "yearly",
                "jobType": ["Full-Time"],
                "jobIndustry": ["Engineering"]
            }
        ]
    }
    jobs = parse_jobicy_payload(payload)
    assert len(jobs) == 1
    job = jobs[0]
    assert job.external_id == "101"
    assert job.title == "Senior Backend Engineer"
    assert job.company == "Acme Tech"
    assert job.location == "USA, Remote"
    assert job.salary_min == 120000.0
    assert job.salary_currency == "USD"

def test_parse_jobicy_missing_required_fields():
    payload = {
        "success": True,
        "jobCount": 2,
        "jobs": [
            {"id": 102, "jobTitle": "", "companyName": "Acme", "url": "https://example.com"},  # Missing title
            {"id": 103, "jobTitle": "Valid Title", "companyName": "Acme", "url": "https://example.com"} # Valid
        ]
    }
    jobs = parse_jobicy_payload(payload)
    assert len(jobs) == 1
    assert jobs[0].external_id == "103"

def test_parse_jobicy_malformed_payload_types():
    with pytest.raises(ParsingError):
        parse_jobicy_payload("Not a JSON dict")

    with pytest.raises(ParsingError):
        parse_jobicy_payload({"success": True})  # Missing 'jobs' key

    with pytest.raises(ParsingError):
        parse_jobicy_payload({"jobs": "Not a list"})
