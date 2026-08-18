import time
import logging
from typing import Callable, Any, TypeVar, Optional
import httpx

logger = logging.getLogger("jobpulse.retry")

T = TypeVar("T")

class RateLimitError(Exception):
    """Raised when rate limit (429) is hit and retries are exhausted."""
    def __init__(self, message: str, retry_after: Optional[int] = None):
        super().__init__(message)
        self.retry_after = retry_after

class SourceUnavailableError(Exception):
    """Raised when HTTP 5xx or network connection errors persist."""
    pass

def execute_with_retry(
    func: Callable[[], T],
    max_retries: int = 3,
    initial_delay: float = 1.0,
    backoff_factor: float = 2.0,
    source_name: str = "source"
) -> T:
    """
    Executes an HTTP request function with exponential backoff and rate limit handling.
    """
    attempt = 0
    delay = initial_delay

    while attempt < max_retries:
        attempt += 1
        try:
            return func()
        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code
            logger.warning(
                f"[{source_name}] HTTP Error {status_code} on attempt {attempt}/{max_retries}: {exc}"
            )

            # Check for Rate Limit (HTTP 429)
            if status_code == 429:
                retry_after_hdr = exc.response.headers.get("Retry-After")
                wait_time = delay
                if retry_after_hdr:
                    try:
                        wait_time = float(retry_after_hdr)
                        logger.info(f"[{source_name}] Server requested Retry-After: {wait_time}s")
                    except ValueError:
                        pass

                if attempt >= max_retries:
                    raise RateLimitError(
                        f"Rate limit (429) exceeded after {max_retries} retries",
                        retry_after=int(wait_time) if retry_after_hdr else None
                    ) from exc
                
                logger.info(f"[{source_name}] Backing off for {wait_time:.2f}s due to 429 rate limit...")
                time.sleep(wait_time)
                delay *= backoff_factor
                continue

            # Transient Server Errors (500, 502, 503, 504)
            if status_code in (500, 502, 503, 504):
                if attempt >= max_retries:
                    raise SourceUnavailableError(
                        f"Source server error {status_code} persisted after {max_retries} attempts"
                    ) from exc
                
                logger.info(f"[{source_name}] Server error {status_code}. Retrying in {delay:.2f}s...")
                time.sleep(delay)
                delay *= backoff_factor
                continue

            # Hard non-retryable errors (e.g. 401, 403, 404)
            raise SourceUnavailableError(f"HTTP {status_code} error from source: {exc}") from exc

        except (httpx.TimeoutException, httpx.NetworkError, httpx.RequestError) as exc:
            logger.warning(
                f"[{source_name}] Network/Timeout error on attempt {attempt}/{max_retries}: {exc}"
            )
            if attempt >= max_retries:
                raise SourceUnavailableError(
                    f"Network request failed after {max_retries} attempts: {exc}"
                ) from exc
            
            logger.info(f"[{source_name}] Retrying after network error in {delay:.2f}s...")
            time.sleep(delay)
            delay *= backoff_factor

    raise SourceUnavailableError(f"[{source_name}] Maximum retry attempts ({max_retries}) exhausted")
