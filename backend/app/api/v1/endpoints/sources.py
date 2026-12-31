"""
Source management endpoints (Admin only)
"""
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from typing import Optional

from app.core.dependencies import require_role
from app.sources.source_manager import source_manager

router = APIRouter()


class SourceUpdate(BaseModel):
    is_enabled: Optional[bool] = None
    configuration: Optional[dict] = None


@router.get("", dependencies=[Depends(require_role(["ADMINISTRATOR"]))])
async def list_sources():
    """List all configured sources"""
    return [info.model_dump() for info in source_manager.list_sources()]


@router.patch("/{source_name}", dependencies=[Depends(require_role(["ADMINISTRATOR"]))])
async def update_source(source_name: str, source_data: SourceUpdate):
    """Update source configuration"""
    source = source_manager.get_source(source_name)
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    if source_data.is_enabled is not None:
        source.is_enabled = source_data.is_enabled
    if source_data.configuration:
        for key, value in source_data.configuration.items():
            setattr(source, key, value)
    return source.get_source_info().model_dump()


@router.post("/{source_name}/test", dependencies=[Depends(require_role(["ADMINISTRATOR"]))])
async def test_source(source_name: str):
    """Test source connectivity"""
    source = source_manager.get_source(source_name)
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    healthy = await source.health_check()
    return {"source_name": source_name, "healthy": healthy}
