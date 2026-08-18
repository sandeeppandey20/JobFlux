import os
import logging
from typing import List, Dict, Any, Optional
import httpx

from app.ingestion.base import JobSource
from app.ingestion.parser import (
    parse_jobicy_payload,
    parse_remotive_payload,
    parse_greenhouse_payload,
    ParsingError,
)
from app.ingestion.retry import execute_with_retry, RateLimitError, SourceUnavailableError
from app.models.job import NormalizedJob

logger = logging.getLogger("jobflux.source")

DEFAULT_USER_AGENT = "JobFlux/1.0 (Resilient Job Ingestion Platform; Assessment Demo)"

class JobicySource(JobSource):
    """Primary Source Adapter: Jobicy Remote Jobs API v2."""

    def __init__(self, api_url: Optional[str] = None, timeout_seconds: float = 10.0, max_retries: int = 3):
        self.api_url = api_url or os.getenv("SOURCE_API_URL", "https://jobicy.com/api/v2/remote-jobs")
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.user_agent = DEFAULT_USER_AGENT

    def get_source_name(self) -> str:
        return "jobicy"

    def fetch_raw_data(self) -> Dict[str, Any]:
        """Fetches raw JSON payload from Jobicy API with timeout and retries."""
        headers = {
            "User-Agent": self.user_agent,
            "Accept": "application/json"
        }

        def _do_request():
            with httpx.Client(timeout=self.timeout_seconds, follow_redirects=True) as client:
                logger.info(f"[jobicy] Requesting API endpoint: {self.api_url}?count=50")
                response = client.get(self.api_url, params={"count": 50}, headers=headers)
                response.raise_for_status()
                return response.json()

        return execute_with_retry(
            _do_request,
            max_retries=self.max_retries,
            source_name=self.get_source_name()
        )

    def parse_payload(self, payload: Any) -> List[NormalizedJob]:
        """Delegates parsing to the Jobicy payload parser."""
        return parse_jobicy_payload(payload, source_name=self.get_source_name())


class GreenhouseSource(JobSource):
    """Greenhouse public Job Board adapter (no auth required)."""

    def __init__(self, board_token: Optional[str] = None, api_url: Optional[str] = None, timeout_seconds: float = 10.0, max_retries: int = 3):
        self.board_token = board_token or os.getenv("GREENHOUSE_BOARD_TOKEN")
        default_template = os.getenv("GREENHOUSE_API_URL", "https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs")
        self.api_url = api_url or (default_template.format(board_token=self.board_token) if self.board_token else default_template)
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.user_agent = DEFAULT_USER_AGENT

    def get_source_name(self) -> str:
        return "greenhouse"

    def fetch_raw_data(self) -> Dict[str, Any]:
        headers = {
            "User-Agent": self.user_agent,
            "Accept": "application/json"
        }

        def _do_request():
            with httpx.Client(timeout=self.timeout_seconds, follow_redirects=True) as client:
                logger.info(f"[greenhouse] Requesting API endpoint: {self.api_url}?content=true")
                response = client.get(self.api_url, params={"content": "true"}, headers=headers)
                response.raise_for_status()
                return response.json()

        return execute_with_retry(_do_request, max_retries=self.max_retries, source_name=self.get_source_name())

    def parse_payload(self, payload: Any) -> List[NormalizedJob]:
        return parse_greenhouse_payload(payload, source_name=self.get_source_name())


class RemotiveSource(JobSource):
    """Fallback Source Adapter: Remotive Remote Jobs API."""

    def __init__(self, api_url: str = "https://remotive.com/api/remote-jobs", timeout_seconds: float = 10.0):
        self.api_url = api_url
        self.timeout_seconds = timeout_seconds

    def get_source_name(self) -> str:
        return "remotive"

    def fetch_raw_data(self) -> Dict[str, Any]:
        headers = {"User-Agent": DEFAULT_USER_AGENT, "Accept": "application/json"}
        def _do_request():
            with httpx.Client(timeout=self.timeout_seconds, follow_redirects=True) as client:
                response = client.get(self.api_url, params={"limit": 20}, headers=headers)
                response.raise_for_status()
                return response.json()
        return execute_with_retry(_do_request, max_retries=2, source_name=self.get_source_name())

    def parse_payload(self, payload: Any) -> List[NormalizedJob]:
        return parse_remotive_payload(payload, source_name=self.get_source_name())


class MockSource(JobSource):
    """
    Sandbox Mock Source Adapter used for controlled failure testing.
    Can simulate: SUCCESS, 429, 500, TIMEOUT, EMPTY, MALFORMED.
    """

    def __init__(self, mode: str = "SUCCESS", retry_after_hdr: Optional[str] = None):
        self.mode = mode.upper()
        self.retry_after_hdr = retry_after_hdr

    def get_source_name(self) -> str:
        return f"mock_{self.mode.lower()}"

    def fetch_raw_data(self) -> Any:
        logger.info(f"[mock] Simulating request in mode: {self.mode}")
        
        def _mock_do_request():
            if self.mode == "SUCCESS":
                return {
                    "success": True,
                    "jobCount": 2,
                    "jobs": [
                        {
                            "id": 9001,
                            "url": "https://example.com/jobs/9001",
                            "jobTitle": "Backend Engineer (Mock)",
                            "companyName": "Acme Corp",
                            "jobGeo": "USA, Remote",
                            "jobDescription": "<p>Build resilient ingestion pipelines.</p>",
                            "pubDate": "2026-08-18T10:00:00+00:00",
                            "salaryMin": 120000,
                            "salaryMax": 150000,
                            "salaryCurrency": "USD",
                            "salaryPeriod": "yearly",
                            "jobType": ["Full-Time"],
                            "jobIndustry": ["Engineering"]
                        },
                        {
                            "id": 9002,
                            "url": "https://example.com/jobs/9002",
                            "jobTitle": "Site Reliability Engineer (Mock)",
                            "companyName": "Beta Inc",
                            "jobGeo": "Worldwide",
                            "jobDescription": "<p>Monitor system health and SLAs.</p>",
                            "pubDate": "2026-08-18T11:00:00+00:00",
                            "salaryMin": 130000,
                            "salaryMax": 160000,
                            "salaryCurrency": "USD",
                            "salaryPeriod": "yearly",
                            "jobType": ["Full-Time"],
                            "jobIndustry": ["DevOps"]
                        }
                    ]
                }

            if self.mode == "429":
                headers = {}
                if self.retry_after_hdr:
                    headers["Retry-After"] = self.retry_after_hdr
                request = httpx.Request("GET", "https://mock.local/api")
                response = httpx.Response(429, headers=headers, request=request, text="Rate limit exceeded")
                raise httpx.HTTPStatusError("429 Too Many Requests", request=request, response=response)

            if self.mode == "500":
                request = httpx.Request("GET", "https://mock.local/api")
                response = httpx.Response(500, request=request, text="Internal Server Error")
                raise httpx.HTTPStatusError("500 Internal Server Error", request=request, response=response)

            if self.mode == "TIMEOUT":
                request = httpx.Request("GET", "https://mock.local/api")
                raise httpx.TimeoutException("Connection timed out after 10 seconds", request=request)

            if self.mode == "EMPTY":
                return {"success": True, "jobCount": 0, "jobs": []}

            if self.mode == "MALFORMED":
                return "<html><body>502 Bad Gateway Server Error</body></html>"

            raise ValueError(f"Unknown mock mode: {self.mode}")

        return execute_with_retry(_mock_do_request, max_retries=2, initial_delay=0.01, source_name=self.get_source_name())

    def parse_payload(self, payload: Any) -> List[NormalizedJob]:
        return parse_jobicy_payload(payload, source_name=self.get_source_name())
