import re
from datetime import datetime, timezone
from typing import Optional
from bs4 import BeautifulSoup

def normalize_whitespace(text: Optional[str]) -> str:
    """Collapses multiple spaces, tabs, and newlines into single spaces and strips leading/trailing space."""
    if not text:
        return ""
    # Replace non-breaking spaces and collapse whitespaces
    cleaned = re.sub(r'[\r\n\t\f\v]+', ' ', text)
    cleaned = re.sub(r'\s+', ' ', cleaned)
    return cleaned.strip()

def strip_html_tags(html_content: Optional[str]) -> str:
    """Strips HTML tags to extract clean plain text when required."""
    if not html_content:
        return ""
    soup = BeautifulSoup(html_content, "html.parser")
    # Remove script and style elements
    for script_or_style in soup(["script", "style"]):
        script_or_style.decompose()
    text = soup.get_text(separator=" ")
    return normalize_whitespace(text)

def normalize_date(date_val: Optional[str | int | float | datetime]) -> Optional[datetime]:
    """
    Parses various date formats (ISO string, unix timestamp integer, datetime object)
    into a timezone-naive UTC datetime object.
    """
    if date_val is None:
        return None

    if isinstance(date_val, datetime):
        if date_val.tzinfo is not None:
            return date_val.astimezone(timezone.utc).replace(tzinfo=None)
        return date_val

    if isinstance(date_val, (int, float)):
        try:
            return datetime.fromtimestamp(date_val, tz=timezone.utc).replace(tzinfo=None)
        except Exception:
            return None

    if isinstance(date_val, str):
        date_str = date_val.strip()
        if not date_str:
            return None
        
        # Try ISO 8601 parsing
        try:
            dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            if dt.tzinfo is not None:
                dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
            return dt
        except ValueError:
            pass

        # Common format fallbacks e.g. "2026-08-18T03:15:03+00:00"
        formats = [
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%dT%H:%M:%S",
            "%a, %d %b %Y %H:%M:%S %z",
            "%a, %d %b %Y %H:%M:%S GMT",
            "%Y-%m-%d"
        ]
        for fmt in formats:
            try:
                dt = datetime.strptime(date_str, fmt)
                if dt.tzinfo is not None:
                    dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
                return dt
            except ValueError:
                continue

    return None

def normalize_location(location: Optional[str]) -> str:
    """Standardizes job location strings."""
    if not location or not location.strip():
        return "Remote"
    cleaned = normalize_whitespace(location)
    # Fix double commas or space formatting
    cleaned = re.sub(r',\s*,', ',', cleaned)
    cleaned = cleaned.strip(', ')
    return cleaned if cleaned else "Remote"
