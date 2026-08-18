from datetime import datetime
from app.services.normalization import (
    normalize_whitespace,
    strip_html_tags,
    normalize_date,
    normalize_location
)

def test_normalize_whitespace():
    assert normalize_whitespace("  Hello   World  \n\t Foo ") == "Hello World Foo"
    assert normalize_whitespace(None) == ""
    assert normalize_whitespace("") == ""

def test_strip_html_tags():
    html = "<div><h3>Job Title</h3><p>Descriptions <script>alert(1)</script> here.</p></div>"
    clean = strip_html_tags(html)
    assert "Job Title Descriptions here." in clean
    assert "<script>" not in clean

def test_normalize_date():
    iso_str = "2026-08-18T10:00:00+00:00"
    dt = normalize_date(iso_str)
    assert dt == datetime(2026, 8, 18, 10, 0, 0)

    # Invalid date returns None safely
    assert normalize_date("not-a-date") is None
    assert normalize_date(None) is None

def test_normalize_location():
    assert normalize_location("  Canada, , USA  ") == "Canada, USA"
    assert normalize_location("") == "Remote"
    assert normalize_location(None) == "Remote"
