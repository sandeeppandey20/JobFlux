# JobFlux — Architectural Decisions (Concise)

Primary decision: use Greenhouse public Job Board API (Dropbox board) as the live demo source.

Selected Source
- Greenhouse public boards — demo board: `dropbox` (`https://boards-api.greenhouse.io/v1/boards/dropbox/jobs?content=true`).
- Rationale: public, unauthenticated JSON job feed with canonical job URLs and stable structured fields (id, title, company_name, content, location, first_published). Low legal/technical risk compared to scraping login-protected sites.

Why not scrape LinkedIn/Indeed/Wellfound/Naukri
- Those platforms often require authentication, present bot/CAPTCHA defenses, and have strict ToS; scraping them risks service blocks and policy violations. Feed-based ingestion avoids those risks and yields far more stable parsing.

Ingestion & Resilience Summary
- Architecture: `JobSource` abstraction → source adapter (Greenhouse) → parser → pipeline → DB (dedupe by `source+external_id`) → source health tracking.
- Retry/backoff: exponential backoff with jitter, respects `Retry-After` on 429, and distinguishes 5xx/timeouts as transient.
- Malformed/empty responses: explicitly detected and logged; malformed records are skipped and do not cause batch failure.
- Deduplication: unique constraint on `(source, external_id)` with fallback to canonical URL hashing when `external_id` absent.
- Source health: `HEALTHY`/`DEGRADED`/`FAILED` states recorded in `source_health` table; ingestion_runs table records run summary.
- MockSource: retained for resilience testing (simulate 429, 500, timeout, malformed, empty payloads).

Operational Notes & Trade-offs
- Time-limit: opted for manual/polled ingestion runner over a background queue due to assessment scope. With a week: schedule workers (Celery/Redis), automatic failover, and Prometheus metrics + alerting.
- Fallbacks: Remotive adapter remains available as a fallback, but Greenhouse (Dropbox) is the chosen primary demo source.

AI & Verification
- AI tools were used for scaffolding and edits; every network-dependent claim (Greenhouse Dropbox board availability, 37 jobs fetched/inserted) was verified by direct HTTP requests and a live ingestion run against the `dropbox` board.

This file is intentionally concise and focused on operationally-relevant decisions for the assessment demo.
