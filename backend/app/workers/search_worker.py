"""
Search worker - Background job for executing searches
"""
from celery import current_task
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime
from typing import Any, Dict, Set
import uuid
from urllib.parse import urlparse, urlsplit, urlunsplit

from app.workers.celery_app import celery_app
from app.core.database import AsyncSessionLocal, run_async
from app.database.models import Search, SearchJob, SearchSource, DiscoveredURL
from app.database.repositories.search_repository import SearchRepository
from app.discovery.query_validator import QueryValidator
from app.sources.source_manager import source_manager
from app.discovery.schemas import SearchQuery


@celery_app.task(bind=True, name="app.workers.search_worker.execute_search")
def execute_search(self, search_id: str) -> Dict[str, Any]:
    """
    Execute a search job in the background
    
    Args:
        search_id: ID of the search to execute
        
    Returns:
        Dictionary with search results
    """
    # Run in a dedicated loop and dispose the async database pool afterward.
    return run_async(_execute_search_async(search_id, self))


async def _execute_search_async(search_id: str, task) -> Dict[str, Any]:
    """Async implementation of search execution"""
    async with AsyncSessionLocal() as db:
        # Get search from database
        search = await SearchRepository.get_by_id(db, uuid.UUID(search_id))
        if not search:
            return {"error": "Search not found"}
        
        # Update search status
        search.status = "running"
        search.started_at = datetime.utcnow()
        await db.commit()
        
        try:
            # The API has already parsed and normalized this query. Reuse the
            # persisted structure so requested limits and source preferences survive.
            structured_query = SearchQuery.model_validate(search.structured_query)
            
            # Validate query
            is_valid, errors = QueryValidator.validate(structured_query)
            if not is_valid:
                search.status = "failed"
                search.error_message = f"Invalid query: {', '.join(errors)}"
                await db.commit()
                return {"error": search.error_message}
            
            # Normalize query
            structured_query = QueryValidator.normalize(structured_query)
            
            # Update search with structured query
            search.structured_query = structured_query.model_dump()
            await db.commit()
            
            # Determine which sources to use
            source_names = None  # Use all enabled sources
            if search.structured_query.get("source_preferences"):
                source_names = search.structured_query["source_preferences"]
            
            # Execute search across sources
            source_results = await source_manager.search_all(
                structured_query,
                source_names=source_names
            )
            
            # Process results from each source
            total_urls = 0
            seen_urls: Set[str] = set()
            for source_name, result in source_results.items():
                # Create search source record
                search_source = SearchSource(
                    search_id=search.id,
                    source_name=source_name,
                    source_type=result.source_name,  # Will be updated from actual source
                    status="completed" if not result.error else "failed",
                    urls_discovered=len(result.urls),
                    error_message=result.error,
                    execution_time_ms=result.execution_time_ms,
                )
                db.add(search_source)
                await db.flush()
                
                # Store discovered URLs
                for url_data in result.urls:
                    canonical_url = _canonical_discovered_url(url_data.url)
                    if canonical_url in seen_urls:
                        continue
                    seen_urls.add(canonical_url)

                    # Extract domain from URL
                    parsed = urlparse(canonical_url)
                    domain = parsed.netloc
                    
                    discovered_url = DiscoveredURL(
                        search_id=search.id,
                        search_source_id=search_source.id,
                        url=canonical_url,
                        domain=domain,
                        title=url_data.title,
                        snippet=url_data.snippet,
                        relevance_score=float(url_data.relevance_score),
                        crawl_status="pending",
                    )
                    db.add(discovered_url)
                    total_urls += 1
                
                await db.commit()
            
            # Update search completion
            successful_sources = [
                source_name
                for source_name, result in source_results.items()
                if not result.error
            ]
            if successful_sources:
                search.status = "completed"
                search.error_message = None
            else:
                search.status = "failed"
                search.error_message = "; ".join(
                    f"{source_name}: {result.error}"
                    for source_name, result in source_results.items()
                    if result.error
                ) or "No configured search sources were available"
            search.completed_at = datetime.utcnow()
            search.actual_count = total_urls
            await db.commit()

            # Queue crawling and downstream lead extraction for discovered URLs.
            if total_urls and successful_sources:
                from app.workers.crawl_worker import crawl_search_urls
                crawl_search_urls.delay(str(search.id))
            
            return {
                "search_id": str(search.id),
                "status": search.status,
                "total_urls": total_urls,
                "sources_used": list(source_results.keys()),
            }
        
        except Exception as e:
            search.status = "failed"
            search.error_message = str(e)
            search.completed_at = datetime.utcnow()
            await db.commit()
            
            return {"error": str(e)}

def _canonical_discovered_url(url: str) -> str:
    parsed = urlsplit(url.strip())
    path = parsed.path.rstrip("/") or "/"
    return urlunsplit((
        parsed.scheme.lower(),
        parsed.netloc.lower(),
        path,
        parsed.query,
        "",
    ))
