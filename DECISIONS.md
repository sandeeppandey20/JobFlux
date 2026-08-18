# JobPulse — Architectural Decisions & Technical Trade-offs

## 1. Source Selection & Terms Boundary
- **Selected Primary Source**: Jobicy API v2 (`https://jobicy.com/api/v2/remote-jobs`).
- **Why**: Low-risk, public JSON feed requiring no authentication, API key, CAPTCHA, or account creation. It supplies clean numeric IDs, structured salary metrics, ISO-8601 timestamps, and generous max count (100 listings/request).
- **Access Boundary & Compliance**: Does NOT bypass authentication, Cloudflare/bot protections, or terms of service. Abides by Jobicy's fair-use mandate by providing direct canonical links to job origins and caching data locally to minimize upstream requests.

## 2. Ingestion Strategy: Public Structured Feed vs. Web Scraping / Headless Browser
- **Why Feed-Based Ingestion over Dynamic HTML Scraping?**
  - Obvious alternative: Playwright/Selenium HTML scraping of dynamic career sites (LinkedIn/Indeed).
  - Decision: Feed-based API ingestion provides **10x higher reliability**, zero fragility to DOM layout changes, lower latency, and zero risk of IP bans or CAPTCHA triggers.
  - Architecture decoupling: The internal pipeline operates strictly on `NormalizedJob` domain models, hiding network and parsing details behind the `JobSource` abstraction interface.

## 3. Resilience & Rate-Limit Strategy
- **Retry Logic**: Exponential backoff with jitter on transient failures (`500, 502, 503, 504`, timeouts).
- **Rate Limiting (HTTP 429)**: Respects server-provided `Retry-After` headers. If exhausted, gracefully transitions source health to `DEGRADED` or `FAILED` without crashing or swallowing errors.
- **Empty & Malformed Payload Handling**: Detects empty or malformed responses explicitly to prevent silent ingestion failure (reporting 0 jobs when API failed).

## 4. Fallback Architecture
- **Adapter Hierarchy**: `JobSource` (ABC) -> `JobicySource` (Primary) | `RemotiveSource` (Fallback) | `MockSource` (Testing Sandbox).
- If `JobicySource` triggers consecutive failures, system health transitions to `DEGRADED`. Operators or automated scripts can hot-swap the active adapter to `RemotiveSource` with zero code changes to database or API layers.

## 5. Time-Limit Trade-off & 1-Week Vision
- **Current Trade-off**: Used polling/manual trigger for ingestion runs instead of an asynchronous distributed task queue (e.g. Celery + Redis / APScheduler).
- **What would be done with a full week**:
  1. Add Redis-backed Celery worker queues for scheduled background ingestion jobs.
  2. Implement automatic adapter failover (automatically switching to `RemotiveSource` when `Jobicy` health drops to `FAILED`).
  3. Add Prometheus metrics scraping endpoints (`/metrics`) and Slack/Webhook alert notifications for source degradation.

## 6. AI Tool Usage & Verification Statement
- **AI Tool Usage**: Used AI assist for boilerplate code generation, CSS layout polish, and initial test fixture structuring.
- **Personally Verified & Changed**:
  1. Verified all live endpoints (Jobicy, Remotive, Himalayas) directly using HTTP requests.
  2. Architected and enforced the repository pattern, database models, and deduplication logic.
  3. Diagnosed and fixed SQLite `StaticPool` in-memory thread isolation issues for pytest execution.
  4. Hand-crafted and verified all 22 pytest unit and integration tests to ensure 100% test suite pass rate.
