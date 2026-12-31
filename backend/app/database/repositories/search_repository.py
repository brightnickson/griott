"""
Search Repository - Database operations for searches
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from typing import Optional, List
from uuid import UUID
from datetime import datetime

from app.database.models import Search, SearchJob, SearchSource, DiscoveredURL


class SearchRepository:
    """Repository for search-related database operations"""
    
    @staticmethod
    async def get_by_id(db: AsyncSession, search_id: UUID) -> Optional[Search]:
        """Get search by ID"""
        result = await db.execute(select(Search).where(Search.id == search_id))
        return result.scalar_one_or_none()
    
    @staticmethod
    async def create(db: AsyncSession, user_id: UUID, search_data: dict) -> Search:
        """Create a new search"""
        search = Search(
            user_id=user_id,
            **search_data
        )
        db.add(search)
        await db.flush()
        await db.refresh(search)
        return search
    
    @staticmethod
    async def update(db: AsyncSession, search: Search, update_data: dict) -> Search:
        """Update search"""
        for key, value in update_data.items():
            setattr(search, key, value)
        await db.flush()
        await db.refresh(search)
        return search
    
    @staticmethod
    async def list_user_searches(
        db: AsyncSession,
        user_id: UUID,
        skip: int = 0,
        limit: int = 20,
        status_filter: Optional[str] = None
    ) -> List[Search]:
        """List searches for a user"""
        query = select(Search).where(Search.user_id == user_id)
        
        if status_filter:
            query = query.where(Search.status == status_filter)
        
        query = query.order_by(Search.created_at.desc()).offset(skip).limit(limit)
        result = await db.execute(query)
        return result.scalars().all()
    
    @staticmethod
    async def get_search_progress(db: AsyncSession, search_id: UUID) -> dict:
        """Get search progress information"""
        search = await SearchRepository.get_by_id(db, search_id)
        if not search:
            return None
        
        # Count jobs
        jobs_result = await db.execute(
            select(SearchJob).where(SearchJob.search_id == search_id)
        )
        jobs = jobs_result.scalars().all()
        
        total_jobs = len(jobs)
        completed_jobs = sum(1 for j in jobs if j.status == "completed")
        failed_jobs = sum(1 for j in jobs if j.status == "failed")
        
        # Count discovered URLs
        urls_result = await db.execute(
            select(DiscoveredURL).where(DiscoveredURL.search_id == search_id)
        )
        total_urls = len(urls_result.scalars().all())
        
        return {
            "search_id": str(search.id),
            "status": search.status,
            "total_jobs": total_jobs,
            "completed_jobs": completed_jobs,
            "failed_jobs": failed_jobs,
            "percentage": int((completed_jobs / total_jobs * 100) if total_jobs > 0 else 0),
            "urls_discovered": total_urls,
            "created_at": search.created_at.isoformat() if search.created_at else None,
            "started_at": search.started_at.isoformat() if search.started_at else None,
            "completed_at": search.completed_at.isoformat() if search.completed_at else None,
        }
