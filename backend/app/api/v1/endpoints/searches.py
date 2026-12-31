"""
Search endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field
from typing import Literal, Optional, List
from uuid import UUID

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.database.models import User
from app.database.repositories.search_repository import SearchRepository
from app.discovery.query_parser import QueryParser
from app.discovery.query_validator import QueryValidator
from app.workers.search_worker import execute_search

router = APIRouter()


class SearchCreate(BaseModel):
    query: str = Field(..., min_length=3, max_length=1000)
    search_intent: Optional[
        Literal["seller", "buyer", "qualification", "need", "general", "learner"]
    ] = None
    target_count: int = Field(default=100, ge=1, le=1000)
    sources: Optional[List[str]] = Field(default_factory=list)
    filters: Optional[dict] = Field(default_factory=dict)


class SearchResponse(BaseModel):
    id: str
    status: str
    original_query: str
    structured_query: dict
    target_count: int
    actual_count: int
    search_intent: str = "general"
    target_type: str = "entity"
    error_message: Optional[str] = None
    created_at: str
    started_at: Optional[str]
    completed_at: Optional[str]


class SearchListResponse(BaseModel):
    id: str
    original_query: str
    status: str
    target_count: int
    actual_count: int
    search_intent: str = "general"
    target_type: str = "entity"
    error_message: Optional[str] = None
    created_at: str
    completed_at: Optional[str]


class SearchStatusResponse(BaseModel):
    search_id: str
    status: str
    progress: dict
    current_stage: Optional[str]
    urls_discovered: int


@router.post("", status_code=status.HTTP_202_ACCEPTED, response_model=SearchResponse)
async def create_search(
    search_data: SearchCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new search"""
    # Intent and target type are inferred from the natural-language query by default.
    interpretation = QueryParser.parse(search_data.query, search_data.search_intent)
    structured_query = interpretation.structured_query
    
    # Override target count if provided
    if search_data.target_count:
        structured_query.target_count = search_data.target_count
    
    # Add source preferences if provided
    if search_data.sources:
        structured_query.source_preferences = search_data.sources
    
    # Validate the query
    is_valid, errors = QueryValidator.validate(structured_query)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"message": "Invalid query", "errors": errors}
        )
    
    # Normalize the query
    structured_query = QueryValidator.normalize(structured_query)
    
    # Create search in database
    search_dict = {
        "original_query": search_data.query,
        "structured_query": structured_query.model_dump(),
        "status": "pending",
        "target_count": structured_query.target_count,
    }
    
    search = await SearchRepository.create(db, current_user.id, search_dict)
    await db.commit()
    
    # Queue background job
    execute_search.delay(str(search.id))
    
    return SearchResponse(
        id=str(search.id),
        status=search.status,
        original_query=search.original_query,
        structured_query=search.structured_query,
        target_count=search.target_count,
        actual_count=search.actual_count,
        search_intent=(search.structured_query or {}).get("search_intent", "general"),
        target_type=(search.structured_query or {}).get("target_type", "entity"),
        error_message=search.error_message,
        created_at=search.created_at.isoformat() if search.created_at else None,
        started_at=search.started_at.isoformat() if search.started_at else None,
        completed_at=search.completed_at.isoformat() if search.completed_at else None,
    )


@router.get("", response_model=List[SearchListResponse])
async def list_searches(
    skip: int = 0,
    limit: int = 20,
    status_filter: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List searches for the current user"""
    searches = await SearchRepository.list_user_searches(
        db,
        current_user.id,
        skip=skip,
        limit=limit,
        status_filter=status_filter
    )
    
    return [
        SearchListResponse(
            id=str(search.id),
            original_query=search.original_query,
            status=search.status,
            target_count=search.target_count,
            actual_count=search.actual_count,
            search_intent=(search.structured_query or {}).get("search_intent", "general"),
            target_type=(search.structured_query or {}).get("target_type", "entity"),
            error_message=search.error_message,
            created_at=search.created_at.isoformat() if search.created_at else None,
            completed_at=search.completed_at.isoformat() if search.completed_at else None,
        )
        for search in searches
    ]


@router.get("/{search_id}", response_model=SearchResponse)
async def get_search(
    search_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get search details"""
    search = await SearchRepository.get_by_id(db, search_id)
    
    if not search:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Search not found"
        )
    
    # Check if user has access (own search or administrator)
    user_roles = {role.name for role in current_user.roles}
    if search.user_id != current_user.id and "ADMINISTRATOR" not in user_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    return SearchResponse(
        id=str(search.id),
        status=search.status,
        original_query=search.original_query,
        structured_query=search.structured_query,
        target_count=search.target_count,
        actual_count=search.actual_count,
        search_intent=(search.structured_query or {}).get("search_intent", "general"),
        target_type=(search.structured_query or {}).get("target_type", "entity"),
        error_message=search.error_message,
        created_at=search.created_at.isoformat() if search.created_at else None,
        started_at=search.started_at.isoformat() if search.started_at else None,
        completed_at=search.completed_at.isoformat() if search.completed_at else None,
    )


@router.get("/{search_id}/status", response_model=SearchStatusResponse)
async def get_search_status(
    search_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get search processing status"""
    search = await SearchRepository.get_by_id(db, search_id)
    
    if not search:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Search not found"
        )
    
    user_roles = {role.name for role in current_user.roles}
    if search.user_id != current_user.id and "ADMINISTRATOR" not in user_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    progress = await SearchRepository.get_search_progress(db, search_id)
    
    # Determine current stage based on status
    stage_map = {
        "pending": "queued",
        "running": "searching",
        "completed": "finished",
        "failed": "error",
        "cancelled": "cancelled",
    }
    
    return SearchStatusResponse(
        search_id=str(search.id),
        status=search.status,
        progress=progress or {},
        current_stage=stage_map.get(search.status),
        urls_discovered=progress.get("urls_discovered", 0) if progress else 0,
    )


@router.get("/{search_id}/results")
async def get_search_results(
    search_id: UUID,
    skip: int = 0,
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get search results (discovered URLs)"""
    from sqlalchemy import func, select
    from sqlalchemy.orm import selectinload
    from app.database.models import DiscoveredURL, LeadSource, DiscoveryResult
    
    search = await SearchRepository.get_by_id(db, search_id)
    
    if not search:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Search not found"
        )
    
    user_roles = {role.name for role in current_user.roles}
    if search.user_id != current_user.id and "ADMINISTRATOR" not in user_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Get discovered URLs
    result = await db.execute(
        select(DiscoveredURL)
        .options(selectinload(DiscoveredURL.source_document))
        .where(DiscoveredURL.search_id == search_id)
        .order_by(DiscoveredURL.created_at)
        .offset(skip)
        .limit(limit)
    )
    urls = result.scalars().all()
    
    # Get total count
    count_result = await db.execute(
        select(func.count()).select_from(DiscoveredURL).where(DiscoveredURL.search_id == search_id)
    )
    total = count_result.scalar()
    status_result = await db.execute(
        select(DiscoveredURL.crawl_status, func.count())
        .where(DiscoveredURL.search_id == search_id)
        .group_by(DiscoveredURL.crawl_status)
    )
    crawl_counts = {
        crawl_status: count
        for crawl_status, count in status_result.all()
    }
    lead_count_result = await db.execute(
        select(func.count(func.distinct(LeadSource.lead_id)))
        .where(LeadSource.search_id == search_id)
    )
    candidates_result = await db.execute(
        select(DiscoveryResult)
        .where(DiscoveryResult.search_id == search_id)
        .order_by(DiscoveryResult.match_score.desc().nullslast(), DiscoveryResult.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    candidates = candidates_result.scalars().all()

    return {
        "search_id": str(search.id),
        "search_status": search.status,
        "search_intent": (search.structured_query or {}).get("search_intent", "general"),
        "target_type": (search.structured_query or {}).get("target_type", "entity"),
        "entity_type": (search.structured_query or {}).get("entity_type", "entity"),
        "plan_confidence": (search.structured_query or {}).get("plan_confidence", 0.0),
        "lead_count": lead_count_result.scalar_one(),
        "crawl_counts": crawl_counts,
        "candidates": [
            {
                "id": str(candidate.id),
                "target_type": candidate.target_type,
                "label": candidate.label,
                "summary": candidate.summary,
                "source_url": candidate.source_url,
                "match_score": float(candidate.match_score) if candidate.match_score is not None else None,
                "evidence": candidate.evidence,
                "public_contacts": candidate.public_contacts or [],
            }
            for candidate in candidates
        ],
        "items": [
            {
                "id": str(url.id),
                "url": url.url,
                "domain": url.domain,
                "title": url.title,
                "snippet": url.snippet,
                "relevance_score": float(url.relevance_score) if url.relevance_score else None,
                "crawl_status": url.crawl_status,
                "crawl_error": url.crawl_error,
                "lead_extraction": (
                    (url.source_document.doc_metadata or {}).get("lead_extraction")
                    if url.source_document
                    else None
                ),
            }
            for url in urls
        ],
        "total": total,
        "page": skip // limit + 1,
        "page_size": limit,
    }


@router.post("/{search_id}/cancel")
async def cancel_search(
    search_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Cancel a running search"""
    search = await SearchRepository.get_by_id(db, search_id)
    
    if not search:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Search not found"
        )
    
    user_roles = {role.name for role in current_user.roles}
    if search.user_id != current_user.id and "ADMINISTRATOR" not in user_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    if search.status not in ["pending", "running"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot cancel a search that is not pending or running"
        )
    
    # Update search status
    search.status = "cancelled"
    search.completed_at = datetime.utcnow()
    await db.commit()
    
    return {"id": str(search.id), "status": "cancelled"}


# Import datetime for use in cancel_search
from datetime import datetime
