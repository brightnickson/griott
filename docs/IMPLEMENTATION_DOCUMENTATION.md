# GRIOT Backend Implementation Documentation

**Document date:** 2026-12-26

This document describes the backend work implemented during the continuation session. It covers functional changes, security changes, API behavior, worker orchestration, exports, validation, and known constraints.

## 1. Implementation Summary

The backend implementation completed the following areas:

1. Administrator user management.
2. Administrator source management.
3. JWT token refresh support.
4. Password verification hardening.
5. Search ownership and administrator access control.
6. Automatic crawling and lead extraction after a source search completes.
7. Search-specific export filtering and source attribution.
8. Lead creation safeguards for documents that do not yield a business name.
9. Improved SSRF protection with DNS resolution and additional private/link-local ranges.
10. Cleanup of remaining backend TODO/place-holder markers.
11. Frontend and backend validation builds.
12. Brave Search provider integration using `BRAVE_SEARCH_API_KEY`.
13. Preservation of requested result limits and source preferences in the worker.
14. Crawl metadata persistence and async-safe source-document loading.
15. Structured organization evidence required before lead creation.
16. Persisted crawl failure diagnostics and lead-extraction outcomes.
17. Per-search result diagnostics and visible frontend API-error states.

## 2. User Management

Implementation: [users.py](/home/bright/griot/backend/app/api/v1/endpoints/users.py)

The user-management API was changed from unimplemented endpoints to functional administrator operations.

### 2.1 List users

**Endpoint:** `GET /api/v1/users`

- Restricted to users with the `ADMINISTRATOR` role.
- Supports pagination with `skip` and `limit`.
- Supports role filtering with `role`.
- Limits the returned page size to 100 records.
- Returns ID, email, username, full name, active status, and assigned roles.

### 2.2 Create user

**Endpoint:** `POST /api/v1/users`

Request fields:

- `email`: valid email address.
- `username`: 3–100 characters.
- `password`: 8–128 characters.
- `full_name`: optional, maximum 255 characters.
- `roles`: optional role list, defaulting to `VIEWER`.

Behavior:

- Ensures the email and username are unique.
- Ensures the default role records exist.
- Rejects unknown role names.
- Hashes the password with bcrypt.
- Creates the user and assigns the requested roles.
- Returns the created user representation.

### 2.3 Update user

**Endpoint:** `PATCH /api/v1/users/{user_id}`

Supported updates:

- `is_active`
- Complete replacement of the user's role list

Behavior:

- Restricted to administrators.
- Returns 404 when the user does not exist.
- Rejects an empty role list.
- Rejects unknown role names.
- Removes roles no longer listed and adds newly requested roles.

### 2.4 Delete user

**Endpoint:** `DELETE /api/v1/users/{user_id}`

- Restricted to administrators.
- Prevents deletion of the current authenticated administrator.
- Returns 404 when the target user does not exist.
- Deletes the user and commits the transaction.
- Returns HTTP 204 on success.

### 2.5 Role loading

The role relationships on [database models](/home/bright/griot/backend/app/database/models.py) now use `selectin` loading so that role names are available reliably when formatting authenticated users and API responses.

## 3. Source Management

Implementation: [sources.py](/home/bright/griot/backend/app/api/v1/endpoints/sources.py)

All source-management endpoints are restricted to the `ADMINISTRATOR` role.

### 3.1 List sources

**Endpoint:** `GET /api/v1/sources`

Returns registered source metadata from the global source manager, including:

- Name
- Source type
- Description
- Enabled state
- API-key requirement
- Rate limit
- Supported filters

### 3.2 Update source

**Endpoint:** `PATCH /api/v1/sources/{source_name}`

Supports:

- Changing `is_enabled`.
- Updating arbitrary registered source configuration values supplied in `configuration`.

The endpoint returns 404 for an unknown source and returns the updated source metadata on success.

**Operational limitation:** these updates are held by the source-manager object at runtime. They are not persisted to a source configuration database table because no such model currently exists.

### 3.3 Test source

**Endpoint:** `POST /api/v1/sources/{source_name}/test`

Calls the source adapter's `health_check()` implementation and returns:

- `source_name`
- `healthy`

## 4. Directory Source Status

Implementation: [directory_source.py](/home/bright/griot/backend/app/sources/directory_source.py)

The directory adapter is no longer documented as an implementation placeholder. Its current behavior remains explicitly provider-neutral:

- It is registered with the source manager.
- It has no external provider configured.
- Searches return an empty result set.
- Search results include a metadata note that no directory provider is configured.
- Its health check reports whether the adapter is enabled.

A real directory provider can be added by implementing `search()`, configuring an API credential, parsing provider results into `DiscoveredURL` objects, and registering the adapter.

## 4.1 Brave Search Provider

Implementation: [brave_search_source.py](/home/bright/griot/backend/app/sources/brave_search_source.py)

Brave Search is the active search provider registered by [source_manager.py](/home/bright/griot/backend/app/sources/source_manager.py). It calls the Brave Web Search API and maps returned URLs, titles, and descriptions to GRIOT's `DiscoveredURL` representation.

Required configuration:

```dotenv
BRAVE_SEARCH_API_KEY=<Brave Search API subscription token>
```

Docker Compose forwards the key to both the API and Celery worker. The adapter is enabled only when the key is present and never returns generated/mock result URLs. HTTP errors are sanitized; request URLs and authorization headers are not included in error messages.

Brave accepts only a fixed set of country codes for its `country` filter. GRIOT sends that filter only for supported codes. Unsupported countries remain in the text query rather than triggering an invalid-parameter response. Google Custom Search remains as legacy code but is not the active source; this project received HTTP 403 from Google for lack of API access.

## 5. Authentication and Password Security

### 5.1 Token refresh

Implementation: [auth.py](/home/bright/griot/backend/app/api/v1/endpoints/auth.py)

**Endpoint:** `POST /api/v1/auth/refresh`

The previous unimplemented 501 response was replaced with functional refresh behavior.

- Uses the existing authenticated-user dependency.
- Requires a valid bearer token.
- Creates a new access token for the current user.
- Returns the same token/user shape used by login.
- Uses the configured access-token lifetime.

The implementation remains stateless; it does not maintain refresh-token records or a token blacklist.

### 5.2 Password verification

Implementation: [security.py](/home/bright/griot/backend/app/core/security.py)

Password verification now:

- Encodes passwords as UTF-8.
- Enforces the bcrypt 72-byte limit consistently during hashing and verification.
- Truncates passwords longer than 72 bytes before bcrypt processing.
- Safely returns `False` for malformed or invalid hashes instead of raising an exception.

This preserves compatibility with passwords handled by the existing registration and login flows.

## 6. Search Authorization

Implementation: [searches.py](/home/bright/griot/backend/app/api/v1/endpoints/searches.py)

Search access checks now allow:

- The search owner.
- An authenticated user with the `ADMINISTRATOR` role.

The following operations now use the improved access check:

- Search details.
- Search status.
- Search discovered results.
- Search cancellation.

Non-authorized users receive HTTP 403. Unknown searches return HTTP 404.

The access check is role-based and does not expose a search merely because it is a valid resource ID.

## 7. Search-to-Crawl-to-Lead Pipeline

Implementation: [search_worker.py](/home/bright/griot/backend/app/workers/search_worker.py)

After a search worker successfully processes source results, it now initiates the downstream pipeline:

1. A search moves from `pending` to `running`.
2. The API parses and normalizes the natural-language query before storing it.
3. The worker validates and reuses the persisted structured query, preserving the requested result limit, filters, and source preferences.
4. Source searches run through the source manager.
5. Source execution and errors are recorded.
6. Discovered URLs are stored with title, snippet, domain, and relevance score.
7. The search is marked `completed` and receives `actual_count`.
8. If URLs were discovered, `crawl_search_urls` is queued.

If parsing or another fatal worker operation fails:

- Search status is set to `failed`.
- `completed_at` is set.
- `error_message` contains the failure detail.

A source-level failure is represented on the source record and may coexist with successful results from other sources.

## 8. Crawling and Lead Orchestration

The search worker now connects discovered URLs to the existing crawl worker pipeline. The crawler persists page titles and JSON-LD structured data alongside extracted text and raw HTML. The source-document repository eager-loads its discovered URL so async lead workers do not trigger unsupported lazy database I/O.

The resulting architecture is:

```text
Search worker
  -> source search
  -> discovered URL records
  -> crawl_search_urls task
  -> crawl_url tasks
  -> SourceDocument record
  -> create_lead_from_document task
  -> lead creation or enrichment
  -> lead scoring and source attribution
```

## 9. Lead Creation Hardening

Implementation: [lead_worker.py](/home/bright/griot/backend/app/workers/lead_worker.py)

The lead worker now requires an explicit organization/business entity name in the page's structured data before creating or enriching a lead. It no longer creates lead names from a host name or article heading when that evidence is absent.

The worker then returns:

- `status: skipped`
- `reason: No structured organization name found`
- The source-document ID

This prevents partial or fabricated records from being inserted solely because a page contained content.

New leads prefer `Organization`, `LocalBusiness`, `Corporation`, and related Schema.org entity names. When the entity declares an HTTP(S) `url`, that canonical website is used for the lead; the crawled source page remains linked separately through `LeadSource`.

Each crawled source document now records lead extraction state (`pending`, `created`, `enriched`, `skipped`, or `failed`) in its JSON metadata. Skipped pages have a plain-language reason; failed extraction records a safe generic message while the Celery exception is still raised for operational logging.

Migration [20241226_0001_crawl_error.py](/home/bright/griot/backend/alembic/versions/20241226_0001_crawl_error.py) adds `discovered_urls.crawl_error`. Crawl failures are mapped to safe messages (for example, robots denial, HTTP status, or rate limit) rather than persisting raw exception text that could contain private URLs or query tokens. After saving the failed crawl state, the worker raises the sanitized failure so Celery marks the task as failed instead of reporting a success-shaped `{"error": ...}` result.

The Research and Leads empty states include an operator-focused car-rental query that differs from the original broad search, and direct users to inspect per-page crawl and extraction outcomes. These diagnostics explain that pages discovered by search are candidates, not automatically verified leads.

### Open-ended discovery and evidence-backed results

Discovery accepts a natural-language query without requiring the user to choose a lead category. `QueryPlanner` infers an internal intent (`buyer`, `seller`, `qualification`, `need`, or `general`) and a flexible target description (`people`, `listings`, `opportunities`, `organizations`, or matching results), preserves the original query, and creates a focused Brave search phrase. Existing API clients may still pass an explicit legacy `search_intent`; the frontend no longer does so.

The Discover form caps requests at 20 results because the current Brave adapter returns at most 20 per search; pagination is not implemented.

Successful crawls create a `DiscoveryResult` independently of the company Lead model. It stores the candidate label/type, source URL, page excerpt, search snippet, ranking score, public page email/phone values when safely attributable, retrieval time, and intent evidence. Exact duplicate source URLs are normalized and deduplicated within a search; people are not merged merely because their names match. Phone values must be close to a phone/contact label; contacts are suppressed for paginated or aggregate listing pages so unrelated sellers' details are not attached to one candidate. The Research endpoint and UI display these candidates with direct source links. Candidate ranking is explicitly not represented as a probability, and source text is not treated as independent verification. Company lead extraction remains conservative and runs only for seller intent with organization targets.

The schema migration [20241226_0002_discovery_results.py](/home/bright/griot/backend/alembic/versions/20241226_0002_discovery_results.py) adds the `discovery_results` table. The UI notes that sources must be publicly accessible and crawls still respect robots.txt, URL safety validation, site rate limits, and HTTP access controls. Search-provider results may include indexed public pages, but do not grant special access to social networks or sites that block crawlers. No authentication or access-control bypass is implemented.

Intent evidence is tagged `explicit` only when the crawled page contains a matching text phrase. Otherwise, a non-general query is tagged `inferred`, with an explanation that no explicit phrase was found. This is a heuristic signal, not proof that a person currently intends to buy or sell. Learner/qualification requests can now use ordinary natural-language search, but individual-profile discovery is only as complete as permitted indexed pages and currently configured sources; no dedicated LinkedIn/social API is configured and no platform access is bypassed.

### Existing-lead enrichment

When a normalized name or website domain matches an existing lead:

- Existing lead fields are enriched from newly extracted information.
- Empty updates are removed.
- New contacts are added.
- A web-crawl source attribution is added.
- The lead is committed with the associated search ID when available.

### New-lead creation

When no existing lead is found:

- The extracted business is classified.
- A normalized business name is stored.
- Website domain, industry, location, social, service, product, and business-type fields are used when available.
- Contact records are created.
- Source attribution is recorded.
- Lead scoring is calculated when a search ID is available.

## 10. Search-Specific Exports

Implementation: [exports.py](/home/bright/griot/backend/app/api/v1/endpoints/exports.py)

Export lead selection now supports a `search_id` filter.

Behavior:

- Leads are joined to `LeadSource` records for the requested search.
- Duplicate lead rows are removed with `DISTINCT`.
- Industry, country, and city filters continue to be applied.
- Results are ordered by discovery date and limited to 10,000 records.

This allows a search-specific export to include only leads attributable to that search rather than exporting all leads globally.

The search results endpoint also returns aggregate crawl counts, the number of source-attributed leads, each URL's crawl error, and the source document's lead-extraction status/reason.

## 11. SSRF and URL Validation

Implementation: [url_validator.py](/home/bright/griot/backend/app/crawler/url_validator.py)

URL validation now checks:

- HTTP/HTTPS scheme.
- Presence of a hostname.
- Explicitly blocked domains.
- Literal blocked IP addresses.
- Private, loopback, link-local, metadata, and IPv6 private ranges.
- Hostname resolution to catch DNS names targeting private addresses.
- Cloud-metadata hostname patterns.
- Private address patterns in URLs.

Additional blocked ranges include:

- `169.254.0.0/16`
- `::1/128`
- `fc00::/7`
- `fe80::/10`

If a hostname cannot be resolved, validation continues rather than failing, preserving existing behavior for DNS/transient resolution cases.

This validation is designed to reduce SSRF risk but is not a complete DNS rebinding defense. Production deployments may additionally need:

- Re-checking resolved IP addresses immediately before and after connection.
- Enforcing resolved-address checks inside the HTTP client.
- Pinning the final HTTP connection to the validated address.
- Redirect validation on every redirect hop.

## 12. User-Visible Validation

### 12.1 Backend tests

The backend test suite was run after the implementation changes.

Result:

- **31 tests passed**
- **1 test skipped**

The suite covered query parsing, URL validation/SSRF behavior, JWT creation and decoding, and the security test module.

The test run emitted deprecation warnings for Pydantic configuration, datetime `utcnow`, pytest-asyncio behavior, and cache-write permissions. None caused test failures.

The current targeted verification after the Brave/pipeline fixes returned **8 passed, 5 deselected**. These tests cover Brave configuration/error handling/result mapping and supported country filters, the structured-organization extraction rule, the unconfigured directory source, and PostgreSQL repository creation/cleanup. The PostgreSQL integration test also verifies the ORM's `doc_metadata` attribute maps to the existing physical `metadata` column and that document retrieval eagerly loads its discovered URL.

A second live test run returned **4 passed, 9 deselected** for authentication/lead retrieval, viewer RBAC, Celery execution, and export creation. One genuine live workflow produced three Brave results, three crawled source documents, and one source-attributed lead with a contact and score. Because those documents were first crawled before the metadata persistence fix, their stored HTML was reparsed once and lead tasks requeued; a clean no-touch retry using the final code remains to be performed. The frontend was verified against real search and lead records; see [END_TO_END_VERIFICATION_REPORT.md](./END_TO_END_VERIFICATION_REPORT.md).

The latest targeted crawler/provider/database run returned **9 passed, 5 deselected**, including crawl-error sanitization. The Accra car-rental search was also inspected live: four crawled pages had no structured organization evidence, and one page rate-limited the crawler with HTTP 429. These outcomes now appear in Research details instead of being hidden by the search's successful provider status.

### 12.2 Frontend build

The Next.js production build was run successfully after the backend work.

Build result:

- Production compilation succeeded.
- Type and lint checks completed.
- All frontend routes were generated.
- The build only emitted the existing Node `localStorage` environment warnings during static generation.

### 12.3 Python compilation

Backend sources and tests compiled successfully with an isolated Python bytecode cache.

## 13. Files Changed or Functionally Completed

The following files received implementation changes:

| Area | File |
|---|---|
| User management | [users.py](/home/bright/griot/backend/app/api/v1/endpoints/users.py) |
| Source management | [sources.py](/home/bright/griot/backend/app/api/v1/endpoints/sources.py) |
| Authentication refresh | [auth.py](/home/bright/griot/backend/app/api/v1/endpoints/auth.py) |
| Password/JWT security | [security.py](/home/bright/griot/backend/app/core/security.py) |
| Search authorization | [searches.py](/home/bright/griot/backend/app/api/v1/endpoints/searches.py) |
| Search worker orchestration | [search_worker.py](/home/bright/griot/backend/app/workers/search_worker.py) |
| Lead worker safeguards | [lead_worker.py](/home/bright/griot/backend/app/workers/lead_worker.py) |
| Search-specific exports | [exports.py](/home/bright/griot/backend/app/api/v1/endpoints/exports.py) |
| SSRF URL validation | [url_validator.py](/home/bright/griot/backend/app/crawler/url_validator.py) |
| Source adapter status | [directory_source.py](/home/bright/griot/backend/app/sources/directory_source.py) |
| Relationship loading | [models.py](/home/bright/griot/backend/app/database/models.py) |
| Brave search provider | [brave_search_source.py](/home/bright/griot/backend/app/sources/brave_search_source.py) |
| Provider registration/configuration | [source_manager.py](/home/bright/griot/backend/app/sources/source_manager.py), [config.py](/home/bright/griot/backend/app/core/config.py), [docker-compose.yml](/home/bright/griot/infrastructure/docker-compose.yml) |
| Crawl metadata and async source loading | [crawl_worker.py](/home/bright/griot/backend/app/workers/crawl_worker.py), [crawl_repository.py](/home/bright/griot/backend/app/database/repositories/crawl_repository.py) |
| Structured business extraction | [business_extractor.py](/home/bright/griot/backend/app/extraction/business_extractor.py), [lead_worker.py](/home/bright/griot/backend/app/workers/lead_worker.py) |
| Crawl failure persistence | [20241226_0001_crawl_error.py](/home/bright/griot/backend/alembic/versions/20241226_0001_crawl_error.py), [crawl_worker.py](/home/bright/griot/backend/app/workers/crawl_worker.py) |
| Search-result diagnostics | [searches.py](/home/bright/griot/backend/app/api/v1/endpoints/searches.py), [searches/page.tsx](/home/bright/griot/frontend/src/app/searches/page.tsx) |
| Frontend error states | [api.ts](/home/bright/griot/frontend/src/lib/api.ts), [discover/page.tsx](/home/bright/griot/frontend/src/app/discover/page.tsx), [leads/page.tsx](/home/bright/griot/frontend/src/app/leads/page.tsx) |
| Generalized discovery planning and evidence | [query_parser.py](/home/bright/griot/backend/app/discovery/query_parser.py), [schemas.py](/home/bright/griot/backend/app/discovery/schemas.py), [models.py](/home/bright/griot/backend/app/database/models.py), [crawl_worker.py](/home/bright/griot/backend/app/workers/crawl_worker.py), [search_worker.py](/home/bright/griot/backend/app/workers/search_worker.py), [20241226_0002_discovery_results.py](/home/bright/griot/backend/alembic/versions/20241226_0002_discovery_results.py) |

## 14. Known Remaining Constraints

The following items are not complete provider implementations or production infrastructure features:

- The directory adapter has no external API provider configured.
- Brave Search requires `BRAVE_SEARCH_API_KEY`; the key is configured in the current development environment but must be managed as a secret in deployments.
- The conservative structured-organization requirement avoids unsupported business names but may skip legitimate sites without Schema.org organization data.
- Runtime source updates are not persisted across restarts.
- Refresh tokens are not implemented; `/auth/refresh` issues a new JWT from the currently authenticated user.
- JWT logout remains client-side for the stateless token model.
- No persistent source configuration model exists.
- Celery cancellation and revocation are not connected to the `/cancel` endpoint.
- The cancel endpoint updates database status but does not guarantee that an already-running Celery task stops immediately.
- DNS and redirect behavior can be strengthened for fully hardened SSRF protection.
- The Google Custom Search adapter is not the active provider. No mock search results are generated when Brave is unconfigured; searches fail with an explicit provider-configuration error.

## 15. Production Readiness Checklist

Before production deployment, complete or review:

1. Configure a strong `SECRET_KEY` and database credentials.
2. Enable database migrations and set `CREATE_TABLES=False`.
3. Configure `BRAVE_SEARCH_API_KEY` in a secret manager and, if desired, a business-directory provider.
4. Configure Celery, Redis, PostgreSQL, and export storage services.
5. Add persistent source configuration storage.
6. Add Celery task revocation and cancellation tracking.
7. Add redirect-by-redirect and connection-time SSRF validation.
8. Replace client-side logout limitations with refresh-token rotation or server-side token revocation if required.
9. Add endpoint integration tests for authentication, admin role enforcement, exports, and search ownership.
10. Move test and runtime dependencies to the supported Python environment declared by `requirements.txt`.
