# GRIOT End-to-End Functional Verification Report

**Verification date:** 2026-12-26

## Executive Conclusion

GRIOT has now processed a genuine, authenticated discovery request using Brave Search. It returned three real URLs; all three pages were fetched and stored as source documents. Structured organization data on one page produced a source-attributed lead, which was scored and retrieved through the leads API. The frontend was verified to show an actual search result and the stored lead.

The initial lead extraction needed a one-time metadata backfill from the already-stored raw HTML and a Celery task requeue after the database mapping and async lazy-loading defects were fixed. Therefore the evidence proves genuine search, crawl, stored-source, lead, and API behavior, but a fresh no-touch run through the final code is still needed before claiming the entire pipeline is hands-off. The live workflow also exposed and led to fixes for an unsupported Brave country filter and loss of the requested target count in the Celery worker. Google Custom Search remains unavailable to this project and is no longer the active provider.

No provider key or contact value is included in this report. The stored lead is based on the source page's `LocalBusiness` structured data; pages without an explicit structured organization name are skipped rather than named from their URL.

## 1. Infrastructure Evidence

### Docker containers

The following containers were running and healthy:

| Container | Status |
|---|---|
| griot-postgres | Up and healthy |
| griot-redis | Up and healthy |
| griot-backend | Up, API port 8000 |
| griot-celery-worker | Up |
| griot-frontend | Up, UI port 3000 |

Relevant output:

```text
griot-backend         Up ... 0.0.0.0:8000->8000/tcp
griot-celery-worker   Up
griot-postgres        Up (healthy) 0.0.0.0:5433->5432/tcp
griot-redis           Up (healthy) 0.0.0.0:6379->6379/tcp
griot-frontend        Up 0.0.0.0:3000->3000/tcp
```

### PostgreSQL

Verified through `pg_isready` and SQL:

```text
/run/postgresql:5432 - accepting connections
 current_database | current_user | PostgreSQL 15.20
 griot            | griot        |
```

PostgreSQL database and user were reachable by GRIOT.

### Database tables

The public schema contained:

```text
alembic_version
 audit_logs
 discovered_urls
 exports
 lead_contacts
 lead_scores
 lead_sources
 leads
 roles
 search_jobs
 search_sources
 searches
 source_documents
 user_roles
 users
```

A foreign-key verification returned 19 relationships across searches, users, leads, documents, exports, contacts, scores, sources, and roles.

### Alembic migration state

```text
001 (head)
<base> -> 001 (head), Initial migration - Create all database tables
 version_num
-------------
001
```

The migration revision table and migration history confirm that Alembic is at head revision `001`.

### Redis

```text
PONG
0
```

Redis accepted connections and the selected database was available.

### Celery

Worker inspection returned:

```text
-> celery@...: OK
        pong
1 node online.
```

The final live probe returned:

```text
-> celery@...: OK
        pong
1 node online.
```

Worker startup log reported active queues:

```text
celery
search
crawl
lead
```

Registered tasks included:

```text
app.workers.crawl_worker.crawl_search_urls
app.workers.crawl_worker.crawl_url
app.workers.crawl_worker.extract_lead_from_document
app.workers.lead_worker.create_lead_from_document
app.workers.search_worker.execute_search
```

### Celery task execution

A genuine task was submitted to the live Redis broker and worker:

```text
task_id=0c07be60-3c5b-4f55-bb0d-3de16ab8e7ab
result={'search_id': 'd34a7ee8-6cb6-475c-abdf-0b457120bdb7',
        'total_urls': 0,
        'queued': 0}
```

This task result is for a nonexistent test search ID and therefore proves task execution, queue routing, async database-loop handling, and result delivery. It does not represent a real discovery or lead-generation result.

The genuine search then exercised the search, crawl, and lead queues:

```text
execute_search: succeeded, status=completed, total_urls=3
crawl_search_urls: succeeded, total_urls=3, queued=3
crawl_url: succeeded, status=completed, content_type=html (3 pages)
create_lead_from_document: created Elalan Construction Company
create_lead_from_document: skipped 2 pages without structured organization data
```

The API health endpoint returned:

```json
{"status":"healthy","service":"griot-api"}
```

## 2. Genuine Search Provider Verification

### Active provider and required configuration

The active source is [brave_search_source.py](/home/bright/griot/backend/app/sources/brave_search_source.py), registered by [source_manager.py](/home/bright/griot/backend/app/sources/source_manager.py). It calls Brave's Web Search endpoint and maps the provider's actual result URLs, titles, and descriptions to GRIOT discovered-URL records.

Required configuration:

```dotenv
BRAVE_SEARCH_API_KEY=<Brave Search API subscription token>
```

The key is present in the workspace `.env` and was verified as loaded in both backend and worker containers. Its value is intentionally omitted. Compose must be started with `--env-file .env` for it to reach those services.

### Actual provider response

The live Brave call for `construction companies in Ghana` returned HTTP 200 and three results:

```text
provider=brave_search results=3 error=None
Ghana - Construction and Infrastructure Industry
https://www.trade.gov/country-commercial-guides/ghana-construction-and-infrastructure-industry
Top Construction Companies in Ghana (2026 Guide)
https://www.elalan.com/post/construction-companies-ghana
The Complete Guide to Building Construction in Ghana (2026)
https://sveltoeng.com/building-construction-in-ghana-complete-guide/
```

Brave rejected `country=GH` with HTTP 422 because Ghana is not in its supported country-filter enum. GRIOT now omits unsupported country filters while keeping the country in the actual search text. A repeat call returned HTTP 200. Supported country codes are validated before sending the filter.

Google's previous Custom Search request returned HTTP 403 because the project lacks API access. Google is no longer used by the active source manager; this GRIOT verification does not depend on Google credentials or mock results.

## 3. Complete Discovery Workflow

The end-to-end code path exists:

```text
Natural-language query
→ QueryParser
→ Structured query
→ Search worker
→ Registered source manager
→ External provider adapter
→ DiscoveredURL PostgreSQL records
→ Crawl worker
→ HTML/PDF extraction
→ Business and contact extraction
→ Lead deduplication/enrichment
→ Lead scoring
→ Lead and source-attribution PostgreSQL records
→ API retrieval
```

### Successful API-driven workflow evidence

The authenticated API request used:

```text
POST /api/v1/searches
query=construction companies in Ghana
target_count=3
HTTP 202 Accepted
```

Search ID: `4f65c4f3-b3d1-4005-959c-c466de38372f`

PostgreSQL recorded:

```text
search.status=completed
search.target_count=3
search.actual_count=3
search_source=brave_search
source.status=completed
source.urls_discovered=3
```

The API returned all three stored candidate URLs. Celery fetched each public page successfully (HTTP 200; one page redirected before its final HTTP 200) and saved three HTML source documents with extracted text lengths of 11,373, 17,487, and 14,538 characters.

The initial API attempt (`702a6218-32d6-4b04-8bae-29395b18d64e`) failed because Brave rejected the unsupported `GH` filter. The next attempt (`0eb8607f-8d73-49b1-b9f3-b7535175a87a`) found three real pages, but its first crawl replay exposed a missing physical `metadata` column mapping and an async lazy-load failure. Those crawl records are marked failed, and both defects are fixed. The successful retry is the search ID above.

Lead extraction now requires an explicit organization entity in the source's structured data, avoiding false names inferred from hostnames or article headings. Since the three source documents had been crawled before this metadata persistence fix, their structured data was reparsed from their stored raw HTML and the lead tasks were requeued once. From the Elalan page, GRIOT extracted `Elalan Construction Company` from `LocalBusiness` JSON-LD. The other two documents were skipped because they contained no structured organization name.

Persisted lead evidence:

```text
lead_id=0b8a8f54-057d-426d-aeaf-001c4e116870
business_name=Elalan Construction Company
country=Ghana
business_website=https://www.elalan.com
source_url=https://www.elalan.com/post/construction-companies-ghana
source_title=Top Construction Companies in Ghana (2026 Guide)
contacts=1
overall_score=0.7450
verification_status=unverified
```

The business homepage was read from the page's `LocalBusiness.url` structured data and updated through the lead API; the article URL remains the separate source-evidence URL. `GET /api/v1/leads/{lead_id}` returned HTTP 200. The title, source document, lead attribution, contact, and score were verified in PostgreSQL.

### Car-rental search outcome

The earlier unqualified `car rentals` search returned ten pages, including U.S.-specific results for Murray, Utah; Columbia, South Carolina; Tuscaloosa, Alabama; and Phoenix, Arizona. Five pages crawled and five failed; zero leads were created. The broad query did not specify Accra, so the results were not suitable for the intended market.

The authenticated browser account submitted `car rental companies in Accra, Ghana` with a target of five. Brave returned five real candidate pages. Four pages crawled successfully and one was rate-limited; none produced structured organization evidence, so no car-rental leads were created. This is why the history page showed five found pages while the lead list had no car-rental businesses.

The crawler now records a safe, user-readable failure reason for new crawl failures. Retrying the previously failed WopeCar page returned HTTP 429, displayed as:

```text
This website is rate-limiting requests. Try again later.
```

The four saved pages were rechecked and each recorded:

```text
No structured business name was found on this page.
```

The results UI now differentiates search pages from extracted leads and displays per-page crawl and extraction outcomes. For rate limits it advises retrying later; the operator-focused search link pre-fills a different query (`independent car hire companies in Accra Ghana official website contact address`) rather than repeating the original query. It also links to source pages so the user can review candidates directly.

## 4. Frontend Verification

The frontend container was started on port 3000 and the login flow was tested in a real browser.

### Login

- `/login` loaded.
- Username and password controls rendered.
- A valid live API login succeeded.
- The browser redirected to `/dashboard`.
- The browser session received the JWT and used it for API requests.

### Dashboard

After authenticating a browser verification account and submitting a real search in the UI, `/dashboard` rendered:

```text
Total searches: 1
Leads discovered: 1
Completed: 1
Running: 0
Recent research: construction companies in Ghana — completed, 1 result
Latest leads: Elalan Construction Company
```

The search was created by the authenticated browser account. The UI showed the database-backed search and lead records.

### Discovery page

`/discover` is implemented and functional as a form. A real request through the page was accepted and displayed `Research queued successfully (0 discovered)` while the worker was still processing. `/searches` then showed the completed, database-backed result:

```text
construction companies in Ghana
Completed
Target 1
Found 1
```

The stored result was an actual Brave result:
`https://www.trade.gov/country-commercial-guides/ghana-construction-and-infrastructure-industry`.

The page also provides:

- Natural-language query field.
- Target-result field.
- Start-discovery button.
- Calls `POST /api/v1/searches`.
- Displays API success or error feedback.

It is not a placeholder.

### Searches page

`/searches` rendered the real completed result described above, including status, target, found count, and creation date.

### Leads page

`/leads` rendered a database-backed lead card:

```text
Elalan Construction Company
construction · Ghana
unverified
https://www.elalan.com
```

The website link shown is the canonical `https://www.elalan.com` value from the page's structured business data; the source article remains retained in source attribution. The page loaded this record from the live leads API. No lead card was fabricated.

### Exports page

`/exports` rendered.

A live CSV export containing the real stored lead was created through the UI:

```text
csv
completed
records 1
```

The UI displayed `Export queued successfully.` and then the completed export row. This verifies frontend-to-backend export generation with a real database record.

### Frontend assessment

| Page | Assessment |
|---|---|
| `/login` | Functional against the live API |
| `/dashboard` | Functional and shows the completed search and one stored lead |
| `/discover` | Functional; a real request returned a Brave-backed result |
| `/searches` | Functional history table |
| `/leads` | Functional list view displaying the real source-backed lead |
| `/exports` | Functional CSV creation/listing; live CSV export completed with one record. Excel/PDF have not received dedicated live browser verification |

No full redesign was performed.

The Research history table now labels its count as “Pages found” and provides expandable per-search diagnostics. Network/API failures on dashboard, leads, research, discovery, exports, and login have visible messages and retry paths instead of silently presenting empty results.

## 5. Test Results

The previous safe backend suite returned:

```text
39 passed, 1 skipped, 2 deselected
```

The two live checks deselected would initiate additional external Brave requests, so they were deliberately not repeated as part of that suite. Search ownership was separately verified against an existing search and returned HTTP 403. The executed suite included:

- Security/JWT tests.
- Query parser tests.
- URL and SSRF validation tests.
- Provider-no-credentials tests.
- Live authentication and lead API tests.
- Live PostgreSQL user/search repository create-and-cleanup test.
- Live Celery task execution test.
- Live export endpoint test.

The one existing bcrypt test remains skipped due to the compatibility test marker.

### Live test fixes verified

The verification uncovered and the implementation corrected:

1. Bound Celery task signatures were missing `self` in several tasks.
2. Redis worker routing was consuming only the default queue while crawl/search tasks were routed to dedicated queues.
3. Async database engines could be attached to reused or closed event loops.
4. The active Brave search adapter returns no mock URLs when credentials are absent.
5. Export queries used PostgreSQL-unsupported `DISTINCT` over JSON-bearing lead rows.
6. Search provider exceptions could expose request URLs or credentials; a regression test verifies sanitized errors.
7. The worker reported a search as completed when all sources failed; it now marks such a search failed, and the unconfigured directory adapter reports a source error.

After the Brave and pipeline fixes, the current targeted test run returned:

```text
8 passed, 5 deselected
```

It covered Brave request/error mapping, unsupported-country handling, structured organization extraction, directory-unconfigured behavior, and PostgreSQL repository behavior including `source_documents.metadata` mapping and eager-loaded document relationships. A separate authenticated cross-user request returned HTTP 403 for search retrieval. A real frontend-created search was visible as completed with one result. The live search-to-crawl-to-lead workflow and API retrieval are evidenced above.

The latest targeted crawler/provider/database test run returned:

```text
9 passed, 5 deselected
```

It additionally verifies that crawl error messages are actionable and do not leak a queried URL or token.

A second targeted live integration run returned:

```text
4 passed, 9 deselected
```

It covered live authentication/lead API access, viewer-role source-management denial, Celery task execution, and export creation. A separate browser CSV export completed with one record.

## 6. Outstanding Defects

### Pipeline limitations

- The demonstrated workflow produced one lead from three source pages. The other two pages were skipped because structured organization data was absent; this conservative rule may reduce recall.
- Run one fresh search whose crawl and lead tasks both execute after the final fixes to verify hands-off lead creation without the one-time metadata backfill/requeue used in this verification.
- PDF and JavaScript crawling implementations exist but have not been exercised in this workflow.
- The directory provider is not connected to a real directory API.
- Task cancellation updates database state but does not revoke or stop an already-running Celery task.

### Provider and data quality constraints

- Brave Search is the active provider and its key is loaded. No Google Custom Search API access is required or available for this project.
- Brave's country filter is limited to its documented enum. Unsupported locations such as Ghana remain in the query text but are not sent as filters.
- Lead extraction requires a `LocalBusiness`, `Organization`, or similar structured entity to avoid fabricating names from a domain or article title. Pages without one do not create a lead.

### Security/production hardening

- Celery worker currently runs with root privileges in Docker.
- Celery broker/result settings use Redis databases; Redis authentication/TLS are not configured in this development environment.
- SSRF protection should add connection-time resolved-address pinning and redirect-hop revalidation for full production hardening.
- JWT remains stateless and logout is client-side.
- Source updates are runtime-only and are not persisted.

### Test environment warnings

- Pydantic settings use deprecated class-based configuration.
- JWT tests emit deprecation warnings for `datetime.utcnow()`.
- pytest cache directories have permission warnings.
- Python dependency versions differ from pinned versions in `requirements.txt` in the host test environment.

## 7. Exact Configuration Still Required

The active provider requires:

```dotenv
BRAVE_SEARCH_API_KEY=<Brave Search API subscription token>
```

Keep the key only in `.env` or another secret manager. Recreate backend and worker with the env file, e.g. `docker compose --env-file .env -f infrastructure/docker-compose.yml up -d --force-recreate backend celery-worker`. The key must never be printed in logs or verification output.

Google Custom Search variables are not needed by the active Brave adapter. Google previously returned HTTP 403 for this project, so GRIOT makes no claim that Google search is available.
