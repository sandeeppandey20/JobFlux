import pytest
import httpx
from app.ingestion.retry import execute_with_retry, RateLimitError, SourceUnavailableError

def test_retry_successful_on_first_try():
    calls = []
    def dummy():
        calls.append(1)
        return "success"
    
    result = execute_with_retry(dummy, max_retries=3, initial_delay=0.01)
    assert result == "success"
    assert len(calls) == 1

def test_retry_exhaustion_on_500():
    calls = []
    def dummy_500():
        calls.append(1)
        req = httpx.Request("GET", "https://example.com")
        resp = httpx.Response(500, request=req)
        raise httpx.HTTPStatusError("Internal Error", request=req, response=resp)

    with pytest.raises(SourceUnavailableError):
        execute_with_retry(dummy_500, max_retries=2, initial_delay=0.01)

    assert len(calls) == 2

def test_retry_handling_429_rate_limit():
    calls = []
    def dummy_429():
        calls.append(1)
        req = httpx.Request("GET", "https://example.com")
        resp = httpx.Response(429, headers={"Retry-After": "0.01"}, request=req)
        raise httpx.HTTPStatusError("Too Many Requests", request=req, response=resp)

    with pytest.raises(RateLimitError) as exc_info:
        execute_with_retry(dummy_429, max_retries=2, initial_delay=0.01)

    assert exc_info.value.retry_after == 0
    assert len(calls) == 2
