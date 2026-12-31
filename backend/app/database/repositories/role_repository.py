"""
Role Repository - Database operations for roles
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional, List

from app.database.models import Role


class RoleRepository:
    """Repository for role-related database operations"""
    
    @staticmethod
    async def get_by_name(db: AsyncSession, name: str) -> Optional[Role]:
        """Get role by name"""
        result = await db.execute(select(Role).where(Role.name == name))
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_by_id(db: AsyncSession, role_id: str) -> Optional[Role]:
        """Get role by ID"""
        result = await db.execute(select(Role).where(Role.id == role_id))
        return result.scalar_one_or_none()
    
    @staticmethod
    async def list_all(db: AsyncSession) -> List[Role]:
        """List all roles"""
        result = await db.execute(select(Role))
        return result.scalars().all()
    
    @staticmethod
    async def create(db: AsyncSession, role_data: dict) -> Role:
        """Create a new role"""
        role = Role(**role_data)
        db.add(role)
        await db.flush()
        await db.refresh(role)
        return role
    
    @staticmethod
    async def ensure_default_roles(db: AsyncSession) -> None:
        """Ensure default roles exist"""
        default_roles = [
            {"name": "ADMINISTRATOR", "description": "Full system access"},
            {"name": "RESEARCHER", "description": "Can create and execute searches"},
            {"name": "ANALYST", "description": "Can review and analyse leads"},
            {"name": "VIEWER", "description": "Read-only access"},
        ]
        
        for role_data in default_roles:
            existing = await RoleRepository.get_by_name(db, role_data["name"])
            if not existing:
                await RoleRepository.create(db, role_data)
