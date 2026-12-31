"""
Lead Worker - Background job for creating leads from extracted data
"""
from celery import current_task
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, Any
import uuid
from datetime import datetime

from app.workers.celery_app import celery_app
from app.core.database import AsyncSessionLocal, run_async
from app.database.models import SourceDocument
from app.database.repositories.lead_repository import LeadRepository
from app.database.repositories.crawl_repository import CrawlRepository
from app.intelligence.business_identifier import BusinessIdentifier
from app.intelligence.deduplicator import Deduplicator
from app.intelligence.enricher import LeadEnricher
from app.intelligence.classifier import LeadClassifier
from app.intelligence.lead_scorer import LeadScorer
from app.intelligence.source_attribution import SourceAttribution


@celery_app.task(bind=True, name="app.workers.lead_worker.create_lead_from_document")
def create_lead_from_document(self, source_document_id: str, search_id: str = None) -> Dict[str, Any]:
    """
    Create a lead from a source document
    
    Args:
        source_document_id: ID of the source document
        search_id: ID of the search (optional)
        
    Returns:
        Dictionary with lead creation results
    """
    return run_async(_create_lead_from_document_async(source_document_id, search_id, self))


async def _create_lead_from_document_async(
    source_document_id: str,
    search_id: str,
    task
) -> Dict[str, Any]:
    """Async implementation of lead creation"""
    async with AsyncSessionLocal() as db:
        # Get source document
        source_document = await CrawlRepository.get_source_document_by_id(
            db, uuid.UUID(source_document_id)
        )
        
        if not source_document:
            return {"error": "Source document not found"}
        
        try:
            # Reconstruct extracted data
            from app.extraction.business_extractor import BusinessExtractor
            from app.extraction.contact_extractor import ContactExtractor
            
            crawled_data = {
                "url": source_document.discovered_url.url if source_document.discovered_url else "",
                "title": source_document.doc_metadata.get("title") if source_document.doc_metadata else None,
                "extracted_text": source_document.extracted_text,
                "content_type": source_document.content_type,
                "metadata": source_document.doc_metadata or {},
                "business_info": {
                    "structured_data": (source_document.doc_metadata or {}).get(
                        "structured_data", []
                    )
                },
            }

            structured_business_name = BusinessExtractor.extract_structured_business_name(
                crawled_data["business_info"]["structured_data"]
            )
            if not structured_business_name:
                source_document.doc_metadata = {
                    **(source_document.doc_metadata or {}),
                    "lead_extraction": {
                        "status": "skipped",
                        "reason": "No structured business name was found on this page.",
                    },
                }
                await db.commit()
                return {
                    "source_document_id": str(source_document.id),
                    "status": "skipped",
                    "reason": "No structured organization name found",
                }

            # Extract business information
            business_info = BusinessExtractor.extract_from_crawled_data(crawled_data)
            business_info["business_name"] = structured_business_name
            
            # Extract contact information
            contacts = ContactExtractor.extract_from_crawled_data(crawled_data)
            business_info["contacts"] = contacts
            
            if not business_info.get("business_name"):
                source_document.doc_metadata = {
                    **(source_document.doc_metadata or {}),
                    "lead_extraction": {
                        "status": "skipped",
                        "reason": "No business name could be verified from this page.",
                    },
                }
                await db.commit()
                return {"source_document_id": str(source_document.id), "status": "skipped", "reason": "No business name extracted"}

            # Normalize business name
            normalised_name = BusinessIdentifier.normalize_business_name(
                business_info.get("business_name")
            )
            
            # Check for existing lead
            existing_lead = None
            if normalised_name:
                existing_lead = await LeadRepository.get_by_normalised_name(db, normalised_name)
            
            if not existing_lead and business_info.get("website"):
                domain = BusinessIdentifier.extract_domain(business_info.get("website"))
                if domain:
                    existing_lead = await LeadRepository.get_by_website_domain(db, domain)
            
            if existing_lead:
                # Enrich existing lead
                enriched_data = LeadEnricher.enrich_lead(
                    {
                        "business_name": existing_lead.business_name,
                        "normalised_name": existing_lead.normalised_name,
                        "description": existing_lead.description,
                        "industry": existing_lead.industry,
                        "country": existing_lead.country,
                        "city": existing_lead.city,
                        "address": existing_lead.address,
                        "website": existing_lead.website,
                        "linkedin_url": existing_lead.linkedin_url,
                    },
                    [business_info]
                )
                
                # Update lead
                update_data = {
                    "description": enriched_data.get("description"),
                    "industry": enriched_data.get("industry"),
                    "country": enriched_data.get("country"),
                    "city": enriched_data.get("city"),
                    "address": enriched_data.get("address"),
                    "website": enriched_data.get("website"),
                    "linkedin_url": enriched_data.get("linkedin_url"),
                    "other_social_urls": enriched_data.get("other_social_urls"),
                    "services": enriched_data.get("services"),
                    "products": enriched_data.get("products"),
                }
                
                # Remove None values
                update_data = {k: v for k, v in update_data.items() if v is not None}
                
                await LeadRepository.update(db, existing_lead, update_data)
                
                # Add new contacts
                for contact in enriched_data.get("contacts", []):
                    await LeadRepository.add_contact(db, existing_lead, contact)
                
                # Add source attribution
                source_attribution = SourceAttribution.create_attribution(
                    source_name="web_crawl",
                    source_type="website",
                    confidence=0.7,
                    contribution_details=SourceAttribution.track_field_contributions(
                        business_info,
                        "web_crawl"
                    )
                )
                
                if search_id:
                    source_attribution["search_id"] = uuid.UUID(search_id)
                await LeadRepository.add_source(
                    db,
                    existing_lead,
                    source_document.id,
                    source_attribution
                )

                source_document.doc_metadata = {
                    **(source_document.doc_metadata or {}),
                    "lead_extraction": {
                        "status": "enriched",
                        "lead_id": str(existing_lead.id),
                    },
                }
                
                await db.commit()
                
                return {
                    "source_document_id": str(source_document.id),
                    "lead_id": str(existing_lead.id),
                    "action": "enriched",
                    "status": "completed",
                }
            
            else:
                # Create new lead
                # Classify
                classifications = LeadClassifier.classify_all(business_info)
                
                # Build lead data
                lead_data = {
                    "business_name": business_info.get("business_name"),
                    "normalised_name": normalised_name,
                    "description": business_info.get("description"),
                    "industry": business_info.get("industry") or classifications.get("industry"),
                    "country": business_info.get("country"),
                    "city": business_info.get("city"),
                    "address": business_info.get("address"),
                    "website": business_info.get("website"),
                    "website_domain": BusinessIdentifier.extract_domain(
                        business_info.get("website")
                    ),
                    "linkedin_url": business_info.get("linkedin_url"),
                    "other_social_urls": business_info.get("other_social_urls"),
                    "services": business_info.get("services"),
                    "products": business_info.get("products"),
                    "business_type": classifications.get("business_type"),
                    "employee_count_range": classifications.get("employee_count_range"),
                    "verification_status": "unverified",
                    "first_discovered_at": datetime.utcnow(),
                    "last_updated_at": datetime.utcnow(),
                }
                
                # Remove None values
                lead_data = {k: v for k, v in lead_data.items() if v is not None}
                
                lead = await LeadRepository.create(db, lead_data)
                
                # Add contacts
                for contact in business_info.get("contacts", []):
                    await LeadRepository.add_contact(db, lead, contact)
                
                # Add source attribution
                source_attribution = SourceAttribution.create_attribution(
                    source_name="web_crawl",
                    source_type="website",
                    confidence=0.7,
                    contribution_details=SourceAttribution.track_field_contributions(
                        business_info,
                        "web_crawl"
                    )
                )
                
                if search_id:
                    source_attribution["search_id"] = uuid.UUID(search_id)
                await LeadRepository.add_source(
                    db,
                    lead,
                    source_document.id,
                    source_attribution
                )
                
                # Calculate score (if search_id provided, use search query)
                if search_id:
                    from app.database.repositories.search_repository import SearchRepository
                    search = await SearchRepository.get_by_id(db, uuid.UUID(search_id))
                    if search:
                        search_query = search.structured_query or {}
                        score_data = LeadScorer.calculate_score(lead_data, search_query)
                        
                        # Extract score fields
                        score_fields = {
                            "overall_score": score_data.get("overall_score"),
                            "industry_match_score": score_data.get("industry_match"),
                            "geographic_match_score": score_data.get("geographic_match"),
                            "business_activity_score": score_data.get("business_activity"),
                            "website_opportunity_score": score_data.get("website_opportunity"),
                            "contact_availability_score": score_data.get("contact_availability"),
                            "information_completeness_score": score_data.get("information_completeness"),
                            "scoring_factors": score_data,
                            "score_explanation": score_data.get("score_explanation"),
                            "search_id": uuid.UUID(search_id),
                        }
                        
                        await LeadRepository.set_score(db, lead, score_fields)

                source_document.doc_metadata = {
                    **(source_document.doc_metadata or {}),
                    "lead_extraction": {
                        "status": "created",
                        "lead_id": str(lead.id),
                    },
                }
                
                await db.commit()
                
                return {
                    "source_document_id": str(source_document.id),
                    "lead_id": str(lead.id),
                    "action": "created",
                    "status": "completed",
                }
        
        except Exception:
            await db.rollback()
            source_document = await CrawlRepository.get_source_document_by_id(
                db, uuid.UUID(source_document_id)
            )
            if source_document:
                source_document.doc_metadata = {
                    **(source_document.doc_metadata or {}),
                    "lead_extraction": {
                        "status": "failed",
                        "reason": "Lead extraction failed unexpectedly. Retry the search or contact support.",
                    },
                }
                await db.commit()
            raise
