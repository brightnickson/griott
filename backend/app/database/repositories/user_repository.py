"""
User Repository - Database operations for users
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional
from uuid import UUID

from app.database.models import User, Role, UserRole


class UserRepository:
    """Repository for user-related database operations"""
    
    @staticmethod
    async def get_by_id(db: AsyncSession, user_id: UUID) -> Optional[User]:
        """Get user by ID"""
        result = await db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_by_email(db: AsyncSession, email: str) -> Optional[User]:
        """Get user by email"""
        result = await db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_by_username(db: AsyncSession, username: str) -> Optional[User]:
        """Get user by username"""
        result = await db.execute(select(User).where(User.username == username))
        return result.scalar_one_or_none()
    
    @staticmethod
    async def create(db: AsyncSession, user_data: dict) -> User:
        """Create a new user"""
        user = User(**user_data)
        db.add(user)
        await db.flush()
        await db.refresh(user)
        return user
    
    @staticmethod
    async def update(db: AsyncSession, user: User, update_data: dict) -> User:
        """Update user"""
        for key, value in update_data.items():
            setattr(user, key, value)
        await db.flush()
        await db.refresh(user)
        return user
    
    @staticmethod
    async def delete(db: AsyncSession, user: User) -> None:
        """Delete user"""
        await db.delete(user)
    
    @staticmethod
    async def list_users(
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        role_filter: Optional[str] = None
    ) -> list[User]:
        """List users with optional filtering"""
        query = select(User)
        
        if role_filter:
            query = query.join(UserRole).join(Role).where(Role.name == role_filter)
        
        query = query.offset(skip).limit(limit)
        result = await db.execute(query)
        return result.scalars().all()
    
    @staticmethod
    async def add_role(db: AsyncSession, user: User, role_name: str, assigned_by: Optional[UUID] = None) -> None:
        """Add a role to a user"""
        role = await db.execute(select(Role).where(Role.name == role_name))
        role = role.scalar_one_or_none()
        
        if not role:
            raise ValueError(f"Role {role_name} not found")
        
        # Check if user already has this role
        existing = await db.execute(
            select(UserRole).where(
                UserRole.user_id == user.id,
                UserRole.role_id == role.id
            )
        )
        if existing.scalar_one_or_none():
            return  # User already has this role
        
        user_role = UserRole(user_id=user.id, role_id=role.id, assigned_by=assigned_by)
        db.add(user_role)
        await db.flush()
    
    @staticmethod
    async def remove_role(db: AsyncSession, user: User, role_name: str) -> None:
        """Remove a role from a user"""
        role = await db.execute(select(Role).where(Role.name == role_name))
        role = role.scalar_one_or_none()
        
        if not role:
            raise ValueError(f"Role {role_name} not found")
        
        user_role = await db.execute(
            select(UserRole).where(
                UserRole.user_id == user.id,
                UserRole.role_id == role.id
            )
        )
        user_role = user_role.scalar_one_or_none()
        
        if user_role:
            await db.delete(user_role)
            await db.flush()
