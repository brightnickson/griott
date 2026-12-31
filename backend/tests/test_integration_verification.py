import os
from uuid import uuid4

import httpx
import pytest

from app.discovery.schemas import SearchQuery
from app.sources.brave_search_source import BraveSearchSource


BASE_URL = os.getenv("GRIOT_TEST_API_URL", "http://localhost:8000")


def live_api_available():
    try:
        return httpx.get(f"{BASE_URL}/health", timeout=2).status_code == 200
    except httpx.RequestError:
        return False


def test_business_extractor_requires_explicit_organization_structured_data():
    from app.extraction.business_extractor import BusinessExtractor

    structured_data = [{
        "@graph": [
            {"@type": "Article", "name": "Top construction companies in Ghana"},
            {"@type": "LocalBusiness", "name": "Elalan Construction Company"},
        ]
    }]

    assert BusinessExtractor.extract_structured_business_name(structured_data) == (
        "Elalan Construction Company"
    )
    assert BusinessExtractor.extract_structured_business_name([
        {"@type": "Article", "name": "Top construction companies in Ghana"}
    ]) is None
    extracted = BusinessExtractor.extract_from_crawled_data({
        "url": "https://www.elalan.com/post/construction-companies-ghana",
        "title": "Top Construction Companies in Ghana (2026 Guide)",
        "extracted_text": "Construction companies in Ghana.",
        "business_info": {"structured_data": [{
            "@type": "LocalBusiness",
            "name": "Elalan Construction Company",
            "url": "https://www.elalan.com",
        }]},
    })
    assert extracted["business_name"] == "Elalan Construction Company"
    assert extracted["website"] == "https://www.elalan.com"


def test_crawl_errors_are_safe_and_actionable():
    from app.workers.crawl_worker import CrawlFailure, _safe_crawl_error

    assert _safe_crawl_error("Blocked by robots.txt") == (
        "This website blocks automated crawling (robots.txt)."
    )
    rate_limit = "This website is rate-limiting requests. Try again later."
    assert _safe_crawl_error("HTTP 429 at https://private.example/path?token=secret") == (
        rate_limit
    )
    assert _safe_crawl_error(CrawlFailure(rate_limit)) == (
        "This website is rate-limiting requests. Try again later."
    )
    generic = _safe_crawl_error(
        "request failed for https://private.example/path?token=secret"
    )
    assert "private.example" not in generic
    assert "secret" not in generic


def test_non_seller_searches_do_not_mark_pages_as_lead_candidates():
    from app.workers.crawl_worker import _lead_extraction_metadata

    buyer = _lead_extraction_metadata("buyer")
    assert buyer["status"] == "candidate"
    assert "not asserted to be a verified company lead" in buyer["reason"]

    person_seller = _lead_extraction_metadata("seller", "person")
    assert person_seller["status"] == "candidate"

def test_intent_evidence_labels_explicit_and_unmatched_text():
    from app.workers.crawl_worker import _intent_evidence

    explicit = _intent_evidence("I am looking to buy a used Toyota car.", "buyer")
    assert explicit["type"] == "explicit"
    assert explicit["quote"] == "I am looking to buy a used Toyota car."

    inferred = _intent_evidence("Toyota vehicles are popular in the region.", "buyer")
    assert inferred["type"] == "inferred"
    assert inferred["quote"] is None
    assert "No explicit intent phrase" in inferred["note"]


def test_aggregated_listing_pages_do_not_attribute_contacts_to_one_person():
    from app.workers.crawl_worker import _is_aggregated_listing_page

    assert _is_aggregated_listing_page(
        "https://example.org/used-toyota?page=6",
        "Used Toyota Cars for Sale",
        "Multiple sellers and prices.",
    )
    assert _is_aggregated_listing_page(
        "https://example.org/used-toyota",
        "Used Toyota Cars for Sale",
        "Price 1. Price 2. Price 3. Private Seller Price 4.",
    )
    assert not _is_aggregated_listing_page(
        "https://example.org/listing/toyota-vitz",
        "Toyota Vitz 2018 for sale",
        "Contact seller for this single Toyota Vitz listing.",
    )


def register_and_login(suffix: str):
    email = f"verify-{suffix}@example.com"
    username = f"verify-{suffix}"
    password = "VerifyPass123!"
    registration = httpx.post(f"{BASE_URL}/api/v1/auth/register", json={
        "email": email,
        "username": username,
        "password": password,
        "full_name": "Verification User",
    }, timeout=10)
    assert registration.status_code == 201

    login = httpx.post(f"{BASE_URL}/api/v1/auth/login", json={
        "username": username,
        "password": password,
    }, timeout=10)
    assert login.status_code == 200
    return login.json()["access_token"]


@pytest.mark.asyncio
async def test_brave_search_without_credentials_returns_error_and_no_urls():
    source = BraveSearchSource()
    source.api_key = ""

    result = await source.search(SearchQuery(
        industry="construction",
        country="Ghana",
        target_count=10,
    ))

    assert result.urls == []
    assert "configured" in (result.error or "").lower()


@pytest.mark.asyncio
async def test_brave_health_check_is_false_without_credentials():
    source = BraveSearchSource()
    source.api_key = ""
    assert await source.health_check() is False


@pytest.mark.asyncio
async def test_directory_source_reports_unconfigured_provider():
    from app.sources.directory_source import DirectorySource

    source = DirectorySource()
    result = await source.search(SearchQuery(
        industry="construction",
        country="Ghana",
        target_count=1,
    ))

    assert result.urls == []
    assert "no business directory provider" in (result.error or "").lower()
    assert await source.health_check() is False


@pytest.mark.asyncio
async def test_brave_search_errors_do_not_leak_api_key(monkeypatch):
    secret = "test-brave-api-key"
    request = httpx.Request(
        "GET",
        "https://api.search.brave.com/res/v1/web/search?q=business",
    )
    response = httpx.Response(
        403,
        json={"error": {"detail": "API key not authorized"}},
        request=request,
    )

    class FailingClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def get(self, *args, **kwargs):
            return response

    monkeypatch.setattr("app.sources.brave_search_source.httpx.AsyncClient", FailingClient)
    source = BraveSearchSource()
    source.api_key = secret

    result = await source.search(SearchQuery(
        industry="construction",
        country="Ghana",
        target_count=1,
    ))

    assert result.urls == []
    assert "HTTP 403" in result.error
    assert secret not in result.error
    assert "X-Subscription-Token" not in result.error


@pytest.mark.asyncio
async def test_brave_search_maps_realistic_provider_results(monkeypatch):
    captured = {}

    class SuccessfulClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def get(self, url, params, headers):
            captured["url"] = url
            captured["params"] = params
            captured["headers"] = headers
            return httpx.Response(
                200,
                json={"web": {"results": [{
                    "title": "Example Construction Ltd",
                    "url": "https://example.org/",
                    "description": "A construction company in Ghana.",
                }]}},
                request=httpx.Request("GET", url),
            )

    monkeypatch.setattr("app.sources.brave_search_source.httpx.AsyncClient", SuccessfulClient)
    source = BraveSearchSource()
    source.api_key = "test-secret"

    result = await source.search(SearchQuery(
        industry="construction",
        country="South Africa",
        target_count=100,
    ))

    assert result.error is None
    assert result.total_results == 1
    assert result.urls[0].url == "https://example.org/"
    assert result.urls[0].title == "Example Construction Ltd"
    assert captured["params"]["country"] == "ZA"
    assert captured["params"]["count"] == 20
    assert captured["headers"]["X-Subscription-Token"] == "test-secret"


@pytest.mark.asyncio
async def test_brave_omits_unsupported_country_filter_but_keeps_location_query(monkeypatch):
    captured = {}

    class SuccessfulClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def get(self, url, params, headers):
            captured.update(params)
            return httpx.Response(
                200,
                json={"web": {"results": []}},
                request=httpx.Request("GET", url),
            )

    monkeypatch.setattr("app.sources.brave_search_source.httpx.AsyncClient", SuccessfulClient)
    source = BraveSearchSource()
    source.api_key = "test-secret"

    result = await source.search(SearchQuery(
        industry="construction",
        country="Ghana",
        target_count=1,
    ))

    assert result.error is None
    assert "Ghana" in captured["q"]
    assert "country" not in captured


def test_public_phone_requires_nearby_contact_label():
    from app.workers.crawl_worker import _public_page_contacts

    assert _public_page_contacts("Price 20260506238") == []
    contacts = _public_page_contacts("Call or WhatsApp seller: 024 123 4567")
    assert contacts == [{"type": "phone", "value": "0241234567"}]


def test_qualification_search_rejects_course_provider_pages():
    from app.workers.crawl_worker import _qualification_person_evidence

    provider = _qualification_person_evidence(
        "Beginner level. 7 hours to complete. 4 modules. Add a shareable certificate.",
        "AI for Everyone: Beginner Course",
        "https://www.coursera.org/learn/ai-for-everyone",
    )
    assert provider["type"] == "not_person_evidence"

    learner_testimonial = _qualification_person_evidence(
        "Read More: I recently completed the AI course offered by Great Learning.",
        "Learner testimonial",
        "https://www.mygreatlearning.com/ai/free-courses",
    )
    assert learner_testimonial["type"] == "not_person_evidence"

    person = _qualification_person_evidence(
        "I am proud to announce that I completed the beginner AI course and earned my certificate.",
        "Jane Doe - Public achievement",
        "https://example.com/profiles/jane-doe",
    )
    assert person["type"] == "explicit"
    assert "completed" in person["quote"].lower()


def test_discovered_url_canonicalization_removes_fragment_and_trailing_slash():
    from app.workers.search_worker import _canonical_discovered_url

    assert _canonical_discovered_url("HTTPS://Example.org/seller/#contact") == (
        "https://example.org/seller"
    )


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("postgres://user:pass@host/db", "postgresql+asyncpg://user:pass@host/db"),
        ("postgresql://user:pass@host/db", "postgresql+asyncpg://user:pass@host/db"),
        (
            "postgresql+asyncpg://user:pass@host/db",
            "postgresql+asyncpg://user:pass@host/db",
        ),
    ],
)
def test_async_database_url_normalizes_postgres_connection_strings(url, expected):
    from app.core.database import async_database_url

    assert async_database_url(url) == expected


def test_render_redis_host_generates_separate_celery_databases():
    from app.core.config import Settings

    settings = Settings(REDIS_HOST="redis.internal", REDIS_PORT=6379)

    assert settings.effective_redis_url == "redis://redis.internal:6379/0"
    assert settings.effective_celery_broker_url == "redis://redis.internal:6379/1"
    assert settings.effective_celery_result_backend == "redis://redis.internal:6379/2"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("search_intent", "expected_terms"),
    [
        ("seller", ['"for sale"', "selling", "seller"]),
        ("buyer", ['"looking to buy"', '"want to buy"', '"seeking to purchase"']),
        ("qualification", ['"I completed"', '"I earned"', '"proud to announce"']),
    ],
)
async def test_brave_query_uses_search_intent_terms(
    monkeypatch,
    search_intent,
    expected_terms,
):
    captured = {}

    class SuccessfulClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def get(self, url, params, headers):
            captured.update(params)
            return httpx.Response(
                200,
                json={"web": {"results": []}},
                request=httpx.Request("GET", url),
            )

    monkeypatch.setattr("app.sources.brave_search_source.httpx.AsyncClient", SuccessfulClient)
    source = BraveSearchSource()
    source.api_key = "test-secret"

    result = await source.search(SearchQuery(
        keywords=["solar", "installation"],
        country="Ghana",
        search_intent=search_intent,
        target_count=1,
    ))

    assert result.error is None
    assert all(term in captured["q"] for term in expected_terms)


@pytest.mark.asyncio
async def test_postgresql_repositories_create_user_search_and_cleanup():
    from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
    from app.database.repositories.role_repository import RoleRepository
    from app.database.repositories.user_repository import UserRepository
    from app.database.repositories.search_repository import SearchRepository
    from app.database.repositories.crawl_repository import CrawlRepository
    from app.database.models import DiscoveredURL, SourceDocument, DiscoveryResult

    engine = create_async_engine("postgresql+asyncpg://griot:griot_password@localhost:5433/griot")
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    suffix = uuid4().hex[:12]

    async with factory() as session:
        await RoleRepository.ensure_default_roles(session)
        user = await UserRepository.create(session, {
            "email": f"repo-{suffix}@example.com",
            "username": f"repo-{suffix}",
            "hashed_password": "hashed",
            "full_name": "Repository Test",
        })
        await UserRepository.add_role(session, user, "VIEWER")
        search = await SearchRepository.create(session, user.id, {
            "original_query": "repository verification",
            "structured_query": {"entity_type": "company"},
            "status": "pending",
            "target_count": 1,
            "actual_count": 0,
        })
        discovered_url = DiscoveredURL(
            search_id=search.id,
            url=f"https://repo-{suffix}.example.com/",
            domain=f"repo-{suffix}.example.com",
            crawl_status="completed",
        )
        session.add(discovered_url)
        await session.flush()
        source_document = SourceDocument(
            discovered_url_id=discovered_url.id,
            content_type="html",
            extracted_text="Repository verification content",
            doc_metadata={"title": "Repository verification"},
            status="processed",
        )
        session.add(source_document)
        await session.commit()
        candidate = DiscoveryResult(
            search_id=search.id,
            source_document_id=source_document.id,
            target_type="organization",
            label="Repository verification candidate",
            summary="A page excerpt that supports this candidate.",
            source_url=discovered_url.url,
            match_score=0.8,
            evidence={"intent_evidence": {"type": "explicit", "quote": "We are seeking bids."}},
            public_contacts=[{"type": "email", "value": "public@example.org"}],
        )
        session.add(candidate)
        await session.commit()

        assert await UserRepository.get_by_id(session, user.id) is not None
        assert await SearchRepository.get_by_id(session, search.id) is not None
        assert candidate.evidence["intent_evidence"]["type"] == "explicit"
        loaded_document = await CrawlRepository.get_source_document_by_id(
            session, source_document.id
        )
        assert loaded_document.doc_metadata["title"] == "Repository verification"
        assert loaded_document.discovered_url.url == discovered_url.url

        await session.delete(source_document)
        await session.delete(discovered_url)
        await session.delete(search)
        await UserRepository.remove_role(session, user, "VIEWER")
        await session.delete(user)
        await session.commit()

    await engine.dispose()


def test_live_authentication_search_and_lead_api():
    if not live_api_available():
        pytest.skip("Live GRIOT API is not running")

    suffix = uuid4().hex[:12]
    token = register_and_login(suffix)
    headers = {"Authorization": f"Bearer {token}"}

    searches = httpx.get(f"{BASE_URL}/api/v1/searches", headers=headers, timeout=10)
    leads = httpx.get(f"{BASE_URL}/api/v1/leads", headers=headers, timeout=10)
    assert searches.status_code == 200
    assert leads.status_code == 200


def test_live_search_ownership_denies_another_user():
    if not live_api_available():
        pytest.skip("Live GRIOT API is not running")

    owner_token = register_and_login(uuid4().hex[:12])
    other_token = register_and_login(uuid4().hex[:12])

    created = httpx.post(
        f"{BASE_URL}/api/v1/searches",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={"query": "construction companies in Ghana", "target_count": 10},
        timeout=10,
    )
    assert created.status_code == 202
    search_id = created.json()["id"]

    denied = httpx.get(
        f"{BASE_URL}/api/v1/searches/{search_id}",
        headers={"Authorization": f"Bearer {other_token}"},
        timeout=10,
    )
    assert denied.status_code == 403


def test_live_source_management_rejects_viewer_role():
    if not live_api_available():
        pytest.skip("Live GRIOT API is not running")

    token = register_and_login(uuid4().hex[:12])
    headers = {"Authorization": f"Bearer {token}"}

    listing = httpx.get(f"{BASE_URL}/api/v1/sources", headers=headers, timeout=10)
    testing = httpx.post(f"{BASE_URL}/api/v1/sources/brave_search/test", headers=headers, timeout=10)
    assert listing.status_code == 403
    assert testing.status_code == 403


def test_live_celery_task_execution():
    if not live_api_available():
        pytest.skip("Live GRIOT API is not running")

    from app.workers.crawl_worker import crawl_search_urls

    task = crawl_search_urls.apply_async(args=[str(uuid4())])
    result = task.get(timeout=60, propagate=False)
    assert task.successful()
    assert isinstance(result, dict)
    assert result.get("queued") == 0


def test_live_export_endpoint_accepts_empty_lead_set():
    if not live_api_available():
        pytest.skip("Live GRIOT API is not running")

    token = register_and_login(uuid4().hex[:12])
    created = httpx.post(
        f"{BASE_URL}/api/v1/exports",
        headers={"Authorization": f"Bearer {token}"},
        json={"export_type": "csv", "include_sources": True},
        timeout=30,
    )
    assert created.status_code == 202
    assert created.json()["status"] in {"completed", "generating"}
