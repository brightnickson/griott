"""
Lead endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field
from typing import Optional, List
from uuid import UUID

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.database.models import User
from app.database.repositories.lead_repository import LeadRepository

router = APIRouter()


class LeadUpdate(BaseModel):
    verification_status: Optional[str] = Field(None, max_length=50)
    business_name: Optional[str] = Field(None, max_length=500)
    description: Optional[str] = Field(None, max_length=2000)
    industry: Optional[str] = Field(None, max_length=100)
    country: Optional[str] = Field(None, max_length=100)
    city: Optional[str] = Field(None, max_length=100)
    address: Optional[str] = Field(None, max_length=500)
    website: Optional[str] = Field(None, max_length=500)
    linkedin_url: Optional[str] = Field(None, max_length=500)
    notes: Optional[str] = Field(None, max_length=2000)


class ContactCreate(BaseModel):
    contact_type: str = Field(..., pattern="^(email|phone)$")
    contact_value: str = Field(..., max_length=255)
    contact_label: Optional[str] = Field(None, max_length=100)
    is_primary: bool = False


class LeadResponse(BaseModel):
    id: str
    business_name: str
    normalised_name: str
    description: Optional[str]
    industry: Optional[str]
    country: Optional[str]
    city: Optional[str]
    address: Optional[str]
    website: Optional[str]
    website_domain: Optional[str]
    linkedin_url: Optional[str]
    verification_status: str
    first_discovered_at: str
    last_updated_at: str


@router.get("", response_model=List[LeadResponse])
async def list_leads(
    skip: int = 0,
    limit: int = 20,
    industry_filter: Optional[str] = None,
    country_filter: Optional[str] = None,
    city_filter: Optional[str] = None,
    min_score: Optional[float] = None,
    search: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List leads with optional filters"""
    if search:
        leads = await LeadRepository.search_leads(db, search, skip, limit)
    else:
        leads = await LeadRepository.list_leads(
            db,
            skip=skip,
            limit=limit,
            industry_filter=industry_filter,
            country_filter=country_filter,
            city_filter=city_filter,
            min_score=min_score
        )
    
    return [
        LeadResponse(
            id=str(lead.id),
            business_name=lead.business_name,
            normalised_name=lead.normalised_name,
            description=lead.description,
            industry=lead.industry,
            country=lead.country,
            city=lead.city,
            address=lead.address,
            website=lead.website,
            website_domain=lead.website_domain,
            linkedin_url=lead.linkedin_url,
            verification_status=lead.verification_status,
            first_discovered_at=lead.first_discovered_at.isoformat() if lead.first_discovered_at else None,
            last_updated_at=lead.last_updated_at.isoformat() if lead.last_updated_at else None,
        )
        for lead in leads
    ]


@router.get("/{lead_id}", response_model=LeadResponse)
async def get_lead(
    lead_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get lead details"""
    lead = await LeadRepository.get_by_id(db, lead_id)
    
    if not lead:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found"
        )
    
    return LeadResponse(
        id=str(lead.id),
        business_name=lead.business_name,
        normalised_name=lead.normalised_name,
        description=lead.description,
        industry=lead.industry,
        country=lead.country,
        city=lead.city,
        address=lead.address,
        website=lead.website,
        website_domain=lead.website_domain,
        linkedin_url=lead.linkedin_url,
        verification_status=lead.verification_status,
        first_discovered_at=lead.first_discovered_at.isoformat() if lead.first_discovered_at else None,
        last_updated_at=lead.last_updated_at.isoformat() if lead.last_updated_at else None,
    )


@router.patch("/{lead_id}", response_model=LeadResponse)
async def update_lead(
    lead_id: UUID,
    lead_data: LeadUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update lead information"""
    lead = await LeadRepository.get_by_id(db, lead_id)
    
    if not lead:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found"
        )
    
    # Update lead with provided data
    update_data = lead_data.model_dump(exclude_unset=True)
    if update_data:
        lead = await LeadRepository.update(db, lead, update_data)
        await db.commit()
    
    return LeadResponse(
        id=str(lead.id),
        business_name=lead.business_name,
        normalised_name=lead.normalised_name,
        description=lead.description,
        industry=lead.industry,
        country=lead.country,
        city=lead.city,
        address=lead.address,
        website=lead.website,
        website_domain=lead.website_domain,
        linkedin_url=lead.linkedin_url,
        verification_status=lead.verification_status,
        first_discovered_at=lead.first_discovered_at.isoformat() if lead.first_discovered_at else None,
        last_updated_at=lead.last_updated_at.isoformat() if lead.last_updated_at else None,
    )


@router.post("/{lead_id}/contacts", status_code=status.HTTP_201_CREATED)
async def add_lead_contact(
    lead_id: UUID,
    contact_data: ContactCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Add a contact to a lead"""
    lead = await LeadRepository.get_by_id(db, lead_id)
    
    if not lead:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found"
        )
    
    # Add contact
    contact = await LeadRepository.add_contact(db, lead, contact_data.model_dump())
    await db.commit()
    
    return {
        "id": str(contact.id),
        "lead_id": str(lead.id),
        "contact_type": contact.contact_type,
        "contact_value": contact.contact_value,
        "contact_label": contact.contact_label,
        "is_primary": contact.is_primary,
    }
