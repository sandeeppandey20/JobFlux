import pytest
from app.ingestion.parser import parse_greenhouse_payload, ParsingError


def test_parse_greenhouse_valid_payload():
    payload = {
        "jobs": [
            {
                "id": 8092296,
                "title": "  Technical Solutions Specialist (Japan)  ",
                "company_name": "  Dropbox  ",
                "location": {"name": "Japan"},
                "content": "<p>Support customers on integrations.</p>",
                "absolute_url": "https://jobs.dropbox.com/listing/8092296?gh_jid=8092296",
                "first_published": "2026-08-01T12:00:00+00:00"
            }
        ],
        "meta": {"total": 1}
    }

    jobs = parse_greenhouse_payload(payload)
    assert len(jobs) == 1
    job = jobs[0]
    assert job.external_id == "8092296"
    assert job.title == "Technical Solutions Specialist (Japan)"
    assert job.company == "Dropbox"
    assert "Support customers" in job.description


def test_parse_greenhouse_missing_required_fields():
    payload = {"jobs": [{"id": 1, "title": "", "company_name": "Dropbox", "absolute_url": ""}, {"id": 2, "title": "Valid", "company_name": "Dropbox", "absolute_url": "https://jobs.dropbox.com/listing/2?gh_jid=2"}], "meta": {"total": 2}}
    jobs = parse_greenhouse_payload(payload)
    assert len(jobs) == 1
    assert jobs[0].external_id == "2"


def test_parse_greenhouse_malformed_payload_types():
    with pytest.raises(ParsingError):
        parse_greenhouse_payload("Not a JSON dict")

    with pytest.raises(ParsingError):
        parse_greenhouse_payload({})  # Missing 'jobs' key

    with pytest.raises(ParsingError):
        parse_greenhouse_payload({"jobs": "Not a list"})
