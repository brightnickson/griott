"""
Lead Repository - Database operations for leads
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from typing import Optional, List
from uuid import UUID
from datetime import datetime

from app.database.models import Lead, LeadSource, LeadContact, LeadScore


class LeadRepository:
    """Repository for lead-related database operations"""
    
    @staticmethod
    async def get_by_id(db: AsyncSession, lead_id: UUID) -> Optional[Lead]:
        """Get lead by ID"""
        result = await db.execute(select(Lead).where(Lead.id == lead_id))
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_by_normalised_name(db: AsyncSession, normalised_name: str) -> Optional[Lead]:
        """Get lead by normalised name"""
        result = await db.execute(
            select(Lead).where(Lead.normalised_name == normalised_name)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_by_website_domain(db: AsyncSession, domain: str) -> Optional[Lead]:
        """Get lead by website domain"""
        result = await db.execute(
            select(Lead).where(Lead.website_domain == domain)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def create(db: AsyncSession, lead_data: dict) -> Lead:
        """Create a new lead"""
        lead = Lead(**lead_data)
        db.add(lead)
        await db.flush()
        await db.refresh(lead)
        return lead
    
    @staticmethod
    async def update(db: AsyncSession, lead: Lead, update_data: dict) -> Lead:
        """Update lead"""
        for key, value in update_data.items():
            setattr(lead, key, value)
        lead.last_updated_at = datetime.utcnow()
        await db.flush()
        await db.refresh(lead)
        return lead
    
    @staticmethod
    async def list_leads(
        db: AsyncSession,
        skip: int = 0,
        limit: int = 20,
        industry_filter: Optional[str] = None,
        country_filter: Optional[str] = None,
        city_filter: Optional[str] = None,
        min_score: Optional[float] = None
    ) -> List[Lead]:
        """List leads with optional filters"""
        query = select(Lead)
        
        if industry_filter:
            query = query.where(Lead.industry == industry_filter)
        
        if country_filter:
            query = query.where(Lead.country == country_filter)
        
        if city_filter:
            query = query.where(Lead.city == city_filter)
        
        if min_score is not None:
            # Join with lead scores
            query = query.join(LeadScore).where(LeadScore.overall_score >= min_score)
        
        query = query.order_by(Lead.first_discovered_at.desc()).offset(skip).limit(limit)
        result = await db.execute(query)
        return result.scalars().all()
    
    @staticmethod
    async def add_contact(db: AsyncSession, lead: Lead, contact_data: dict) -> LeadContact:
        """Add a contact to a lead"""
        contact = LeadContact(lead_id=lead.id, **contact_data)
        db.add(contact)
        await db.flush()
        await db.refresh(contact)
        return contact
    
    @staticmethod
    async def add_source(
        db: AsyncSession,
        lead: Lead,
        source_document_id: UUID,
        source_data: dict
    ) -> LeadSource:
        """Add a source attribution to a lead"""
        source = LeadSource(
            lead_id=lead.id,
            source_document_id=source_document_id,
            **source_data
        )
        db.add(source)
        await db.flush()
        await db.refresh(source)
        return source
    
    @staticmethod
    async def set_score(db: AsyncSession, lead: Lead, score_data: dict) -> LeadScore:
        """Set or update lead score"""
        # Check if score already exists
        from sqlalchemy import select
        result = await db.execute(
            select(LeadScore).where(LeadScore.lead_id == lead.id)
        )
        existing_score = result.scalar_one_or_none()
        
        if existing_score:
            # Update existing
            for key, value in score_data.items():
                setattr(existing_score, key, value)
            existing_score.calculated_at = datetime.utcnow()
            await db.flush()
            await db.refresh(existing_score)
            return existing_score
        else:
            # Create new
            score = LeadScore(lead_id=lead.id, **score_data)
            db.add(score)
            await db.flush()
            await db.refresh(score)
            return score
    
    @staticmethod
    async def search_leads(
        db: AsyncSession,
        search_term: str,
        skip: int = 0,
        limit: int = 20
    ) -> List[Lead]:
        """Search leads by name or description"""
        search_pattern = f"%{search_term}%"
        
        query = select(Lead).where(
            or_(
                Lead.business_name.ilike(search_pattern),
                Lead.description.ilike(search_pattern),
            )
        )
        
        query = query.order_by(Lead.first_discovered_at.desc()).offset(skip).limit(limit)
        result = await db.execute(query)
        return result.scalars().all()
