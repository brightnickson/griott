"""Brave Search API source adapter."""
import time
from typing import Any, Dict, Optional

import httpx

from app.core.config import settings
from app.discovery.schemas import SearchQuery
from app.discovery.query_parser import QueryPlanner
from app.sources.base_source import DiscoveredURL, SearchResult, SearchSource, SourceInfo
from app.sources.rate_limiter import rate_limiter


class BraveSearchSource(SearchSource):
    """Search the web using Brave's independent search index."""

    base_url = "https://api.search.brave.com/res/v1/web/search"

    def __init__(self):
        super().__init__()
        self.name = "brave_search"
        self.source_type = "search_engine"
        self.description = "Brave Search API for web discovery"
        self.api_key = settings.BRAVE_SEARCH_API_KEY
        self.is_enabled = bool(self.api_key)
        self.requires_api_key = True
        self.rate_limit = 1

    async def search(
        self,
        query: SearchQuery,
        filters: Optional[Dict[str, Any]] = None,
    ) -> SearchResult:
        started_at = time.monotonic()
        if not self.api_key:
            return SearchResult(
                source_name=self.name,
                urls=[],
                total_results=0,
                execution_time_ms=0,
                error="Brave Search API key is not configured",
            )

        await rate_limiter.acquire(self.name, self.rate_limit)
        query_text = (
            query.search_phrases[0]
            if query.search_phrases
            else QueryPlanner.build_search_phrase(
                self.build_search_query(query),
                query.search_intent,
                query.entity_type,
            )
        )
        params: Dict[str, Any] = {
            "q": query_text,
            "count": min(query.target_count, 20),
            "text_decorations": False,
            "spellcheck": False,
        }
        country_codes = {
            "argentina": "AR",
            "australia": "AU",
            "austria": "AT",
            "belgium": "BE",
            "brazil": "BR",
            "canada": "CA",
            "chile": "CL",
            "china": "CN",
            "denmark": "DK",
            "finland": "FI",
            "france": "FR",
            "germany": "DE",
            "greece": "GR",
            "hong kong": "HK",
            "india": "IN",
            "indonesia": "ID",
            "italy": "IT",
            "japan": "JP",
            "south korea": "KR",
            "malaysia": "MY",
            "mexico": "MX",
            "netherlands": "NL",
            "new zealand": "NZ",
            "norway": "NO",
            "philippines": "PH",
            "poland": "PL",
            "portugal": "PT",
            "russia": "RU",
            "saudi arabia": "SA",
            "south africa": "ZA",
            "spain": "ES",
            "sweden": "SE",
            "switzerland": "CH",
            "taiwan": "TW",
            "turkey": "TR",
            "united kingdom": "GB",
            "united states": "US",
        }
        supported_countries = set(country_codes.values()) | {"ALL"}
        if query.country:
            country = query.country.strip()
            country_code = country_codes.get(country.lower(), country.upper())
            if country_code in supported_countries:
                params["country"] = country_code
        if query.country or query.city:
            params["search_lang"] = "en"

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(
                    self.base_url,
                    params=params,
                    headers={
                        "Accept": "application/json",
                        "X-Subscription-Token": self.api_key,
                    },
                )
                response.raise_for_status()
                data = response.json()

            web_results = data.get("web", {}).get("results", [])
            urls = [
                DiscoveredURL(
                    url=item["url"],
                    title=item.get("title"),
                    snippet=item.get("description"),
                    relevance_score=max(0.0, min(1.0, 1.0 - index * 0.05)),
                    source_metadata={"provider": "Brave Search"},
                )
                for index, item in enumerate(web_results)
                if item.get("url", "").startswith(("http://", "https://"))
            ]
            return SearchResult(
                source_name=self.name,
                urls=urls,
                total_results=len(urls),
                execution_time_ms=int((time.monotonic() - started_at) * 1000),
                metadata={"provider": "Brave Search", "query": query_text},
            )
        except httpx.HTTPStatusError as exc:
            error = f"Brave Search API returned HTTP {exc.response.status_code}"
            try:
                provider_error = exc.response.json().get("error", {})
                message = provider_error.get("detail")
                if message:
                    error = f"{error}: {message}"
                field_errors = provider_error.get("meta", {}).get("errors", [])
                fields = sorted({
                    str(item["loc"][-1])
                    for item in field_errors
                    if isinstance(item, dict) and item.get("loc")
                })
                if fields:
                    error = (
                        f"Brave Search API rejected parameter(s): {', '.join(fields)}"
                    )
            except (ValueError, AttributeError):
                pass
            return SearchResult(
                source_name=self.name,
                urls=[],
                total_results=0,
                execution_time_ms=int((time.monotonic() - started_at) * 1000),
                error=error,
            )
        except httpx.HTTPError as exc:
            return SearchResult(
                source_name=self.name,
                urls=[],
                total_results=0,
                execution_time_ms=int((time.monotonic() - started_at) * 1000),
                error=f"Brave Search HTTP error: {type(exc).__name__}",
            )
        except (ValueError, KeyError, TypeError) as exc:
            return SearchResult(
                source_name=self.name,
                urls=[],
                total_results=0,
                execution_time_ms=int((time.monotonic() - started_at) * 1000),
                error=f"Invalid Brave Search response: {type(exc).__name__}",
            )

    async def health_check(self) -> bool:
        if not self.api_key:
            return False
        result = await self.search(SearchQuery(keywords=["test"], target_count=1))
        return result.error is None

    def get_source_info(self) -> SourceInfo:
        return SourceInfo(
            name=self.name,
            source_type=self.source_type,
            description=self.description,
            is_enabled=self.is_enabled,
            requires_api_key=self.requires_api_key,
            rate_limit=self.rate_limit,
            supported_filters=["industry", "country", "city", "keywords"],
        )
