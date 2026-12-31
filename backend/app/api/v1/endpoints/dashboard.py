"""
Dashboard endpoints.
"""
from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.database.models import User, Search, Lead, Export, LeadSource

router = APIRouter()


@router.get("/stats")
async def get_dashboard_stats(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    search_count = (await db.execute(select(func.count(Search.id)).where(Search.user_id == current_user.id))).scalar_one()
    lead_count = (await db.execute(select(func.count(Lead.id)))).scalar_one()

    recent_searches = (await db.execute(select(Search).where(Search.user_id == current_user.id).order_by(Search.created_at.desc()).limit(5))).scalars().all()
    recent_exports = (await db.execute(select(Export).where(Export.user_id == current_user.id).order_by(Export.created_at.desc()).limit(5))).scalars().all()

    source_rows = (await db.execute(select(LeadSource.source_name, func.count(LeadSource.source_document_id)).group_by(LeadSource.source_name).limit(10))).all()

    return {
        "total_searches": search_count,
        "total_leads": lead_count,
        "unique_businesses": lead_count,
        "recent_searches": [{
            "id": str(s.id), "user_id": str(s.user_id), "original_query": s.original_query,
            "structured_query": s.structured_query or {}, "status": s.status,
            "target_count": s.target_count, "actual_count": s.actual_count,
            "created_at": s.created_at.isoformat() if s.created_at else None,
        } for s in recent_searches],
        "source_performance": [{"source_name": name or "Unknown", "success_rate": 1.0, "total_searches": count} for name, count in source_rows],
        "recent_exports": [{"id": str(e.id), "user_id": str(e.user_id), "export_type": e.export_type,
                            "status": e.status, "record_count": e.record_count,
                            "created_at": e.created_at.isoformat() if e.created_at else None} for e in recent_exports],
    }
