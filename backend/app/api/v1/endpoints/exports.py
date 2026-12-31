"""
Export endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, Literal
from uuid import UUID
from pathlib import Path
from datetime import datetime, timedelta
import csv

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.config import settings
from app.database.models import User, Lead, Export, LeadSource

router = APIRouter()


class ExportCreate(BaseModel):
    export_type: Literal["csv", "excel", "pdf"]
    search_id: Optional[UUID] = None
    filters: Optional[dict] = None
    include_sources: bool = True


def _export_rows(leads):
    return [[
        "Business Name", "Industry", "Country", "City", "Website",
        "Verification Status", "Description"
    ]] + [[
        lead.business_name, lead.industry or "", lead.country or "",
        lead.city or "", lead.website or "", lead.verification_status,
        lead.description or ""
    ] for lead in leads]


async def _get_leads(db: AsyncSession, search_id: Optional[UUID], filters: Optional[dict]):
    query = select(Lead)
    if search_id:
        lead_ids = select(LeadSource.lead_id).where(LeadSource.search_id == search_id)
        query = query.where(Lead.id.in_(lead_ids))
    if filters:
        if filters.get("industry"):
            query = query.where(Lead.industry == filters["industry"])
        if filters.get("country"):
            query = query.where(Lead.country == filters["country"])
        if filters.get("city"):
            query = query.where(Lead.city == filters["city"])
    query = query.order_by(Lead.first_discovered_at.desc()).limit(10000)
    result = await db.execute(query)
    return result.scalars().all()


@router.post("", status_code=status.HTTP_202_ACCEPTED)
async def create_export(
    export_data: ExportCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    export_dir = Path(settings.EXPORTS_DIR)
    export_dir.mkdir(parents=True, exist_ok=True)
    export = Export(
        user_id=current_user.id,
        search_id=export_data.search_id,
        export_type=export_data.export_type,
        filters=export_data.filters,
        status="generating",
    )
    db.add(export)
    await db.flush()

    leads = await _get_leads(db, export_data.search_id, export_data.filters)
    rows = _export_rows(leads)
    filename = f"griot-{export.id}.{ 'xlsx' if export_data.export_type == 'excel' else export_data.export_type }"
    path = export_dir / filename

    try:
        if export_data.export_type == "csv":
            with path.open("w", newline="", encoding="utf-8") as file:
                csv.writer(file).writerows(rows)
        elif export_data.export_type == "excel":
            from openpyxl import Workbook
            workbook = Workbook()
            sheet = workbook.active
            sheet.title = "Leads"
            for row in rows:
                sheet.append(row)
            workbook.save(path)
        else:
            from reportlab.lib.pagesizes import A4
            from reportlab.pdfgen import canvas
            pdf = canvas.Canvas(str(path), pagesize=A4)
            width, height = A4
            y = height - 40
            pdf.setFont("Helvetica-Bold", 16)
            pdf.drawString(40, y, "GRIOT Lead Export")
            y -= 30
            pdf.setFont("Helvetica", 9)
            for row in rows:
                line = " | ".join(str(value)[:120] for value in row)
                pdf.drawString(40, y, line)
                y -= 14
                if y < 40:
                    pdf.showPage(); pdf.setFont("Helvetica", 9); y = height - 40
            pdf.save()

        export.status = "completed"
        export.file_path = str(path)
        export.file_size_bytes = path.stat().st_size
        export.record_count = len(leads)
        export.completed_at = datetime.utcnow()
        export.expires_at = datetime.utcnow() + timedelta(days=settings.EXPORT_FILE_RETENTION_DAYS)
        await db.commit()
        await db.refresh(export)
        return {"id": str(export.id), "status": export.status, "record_count": export.record_count}
    except Exception as exc:
        export.status = "failed"
        export.error_message = str(exc)
        await db.commit()
        raise HTTPException(status_code=500, detail="Export generation failed")


@router.get("")
async def list_exports(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Export).where(Export.user_id == current_user.id).order_by(Export.created_at.desc()).limit(100))
    exports = result.scalars().all()
    return [{
        "id": str(item.id), "user_id": str(item.user_id), "search_id": str(item.search_id) if item.search_id else None,
        "export_type": item.export_type, "filters": item.filters, "status": item.status,
        "file_path": item.file_path, "file_size_bytes": item.file_size_bytes,
        "record_count": item.record_count, "error_message": item.error_message,
        "created_at": item.created_at.isoformat() if item.created_at else None,
        "completed_at": item.completed_at.isoformat() if item.completed_at else None,
        "expires_at": item.expires_at.isoformat() if item.expires_at else None,
    } for item in exports]


@router.get("/{export_id}")
async def get_export(export_id: UUID, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    export = await db.get(Export, export_id)
    if not export or export.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Export not found")
    return {"id": str(export.id), "status": export.status, "record_count": export.record_count,
            "file_size_bytes": export.file_size_bytes, "error_message": export.error_message}


@router.get("/{export_id}/download")
async def download_export(export_id: UUID, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    export = await db.get(Export, export_id)
    if not export or export.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Export not found")
    if export.status != "completed" or not export.file_path or not Path(export.file_path).exists():
        raise HTTPException(status_code=409, detail="Export is not available for download")
    media = {"csv": "text/csv", "excel": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "pdf": "application/pdf"}
    suffix = "xlsx" if export.export_type == "excel" else export.export_type
    return FileResponse(export.file_path, media_type=media[export.export_type], filename=f"griot-leads.{suffix}")
