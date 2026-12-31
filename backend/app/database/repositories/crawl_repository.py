"""
Crawl Repository - Database operations for crawling
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import joinedload
from typing import Optional, List
from uuid import UUID

from app.database.models import DiscoveredURL, SourceDocument


class CrawlRepository:
    """Repository for crawl-related database operations"""
    
    @staticmethod
    async def get_discovered_url_by_id(db: AsyncSession, url_id: UUID) -> Optional[DiscoveredURL]:
        """Get discovered URL by ID"""
        result = await db.execute(select(DiscoveredURL).where(DiscoveredURL.id == url_id))
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_pending_urls_for_search(
        db: AsyncSession,
        search_id: UUID,
        limit: int = 100
    ) -> List[DiscoveredURL]:
        """Get pending URLs for a search"""
        result = await db.execute(
            select(DiscoveredURL)
            .where(DiscoveredURL.search_id == search_id)
            .where(DiscoveredURL.crawl_status == "pending")
            .limit(limit)
        )
        return result.scalars().all()
    
    @staticmethod
    async def get_source_document_by_id(
        db: AsyncSession,
        doc_id: UUID
    ) -> Optional[SourceDocument]:
        """Get source document by ID"""
        result = await db.execute(
            select(SourceDocument).options(joinedload(SourceDocument.discovered_url))
            .where(SourceDocument.id == doc_id)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def create_source_document(
        db: AsyncSession,
        doc_data: dict
    ) -> SourceDocument:
        """Create a new source document"""
        doc = SourceDocument(**doc_data)
        db.add(doc)
        await db.flush()
        await db.refresh(doc)
        return doc
    
    @staticmethod
    async def update_discovered_url_status(
        db: AsyncSession,
        url_id: UUID,
        status: str
    ) -> DiscoveredURL:
        """Update discovered URL crawl status"""
        url = await CrawlRepository.get_discovered_url_by_id(db, url_id)
        if url:
            url.crawl_status = status
            await db.flush()
            await db.refresh(url)
        return url
