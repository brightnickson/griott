"""
User management endpoints (Admin only)
"""
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, List
from uuid import UUID

from app.core.database import get_db
from app.core.dependencies import require_role
from app.core.security import get_password_hash
from app.database.models import User
from app.database.repositories.user_repository import UserRepository
from app.database.repositories.role_repository import RoleRepository

router = APIRouter()


class UserCreate(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=100)
    password: str = Field(..., min_length=8, max_length=128)
    full_name: Optional[str] = Field(None, max_length=255)
    roles: List[str] = Field(default_factory=lambda: ["VIEWER"])


class UserUpdate(BaseModel):
    is_active: Optional[bool] = None
    roles: Optional[List[str]] = None


def _user_response(user: User) -> dict:
    return {
        "id": str(user.id),
        "email": user.email,
        "username": user.username,
        "full_name": user.full_name,
        "is_active": user.is_active,
        "roles": [role.name for role in user.roles],
    }


@router.get("", dependencies=[Depends(require_role(["ADMINISTRATOR"]))])
async def list_users(skip: int = 0, limit: int = 100, role: Optional[str] = None, db: AsyncSession = Depends(get_db)):
    """List all users"""
    users = await UserRepository.list_users(db, skip=skip, limit=min(limit, 100), role_filter=role)
    return [_user_response(user) for user in users]


@router.post("", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_role(["ADMINISTRATOR"]))])
async def create_user(user_data: UserCreate, db: AsyncSession = Depends(get_db)):
    """Create a new user"""
    if await UserRepository.get_by_email(db, user_data.email):
        raise HTTPException(status_code=409, detail="Email already registered")
    if await UserRepository.get_by_username(db, user_data.username):
        raise HTTPException(status_code=409, detail="Username already taken")

    await RoleRepository.ensure_default_roles(db)
    unknown_roles = [name for name in user_data.roles if not await RoleRepository.get_by_name(db, name)]
    if unknown_roles:
        raise HTTPException(status_code=400, detail=f"Unknown roles: {', '.join(unknown_roles)}")

    user = await UserRepository.create(db, {
        "email": user_data.email,
        "username": user_data.username,
        "full_name": user_data.full_name,
        "hashed_password": get_password_hash(user_data.password),
    })
    for role_name in user_data.roles:
        await UserRepository.add_role(db, user, role_name)
    await db.commit()
    await db.refresh(user)
    return _user_response(user)


@router.patch("/{user_id}", dependencies=[Depends(require_role(["ADMINISTRATOR"]))])
async def update_user(user_id: UUID, user_data: UserUpdate, db: AsyncSession = Depends(get_db)):
    """Update user information"""
    user = await UserRepository.get_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    update_data = user_data.model_dump(exclude_unset=True, exclude={"roles"})
    if update_data:
        user = await UserRepository.update(db, user, update_data)

    if user_data.roles is not None:
        if not user_data.roles:
            raise HTTPException(status_code=400, detail="A user must have at least one role")
        await RoleRepository.ensure_default_roles(db)
        for role_name in user_data.roles:
            if not await RoleRepository.get_by_name(db, role_name):
                raise HTTPException(status_code=400, detail=f"Unknown role: {role_name}")
        for role in list(user.roles):
            if role.name not in user_data.roles:
                await UserRepository.remove_role(db, user, role.name)
        for role_name in user_data.roles:
            await UserRepository.add_role(db, user, role_name)

    await db.commit()
    await db.refresh(user)
    return _user_response(user)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_role(["ADMINISTRATOR"]))])
async def delete_user(user_id: UUID, current_user: User = Depends(require_role(["ADMINISTRATOR"])), db: AsyncSession = Depends(get_db)):
    """Delete a user"""
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot delete the current user")
    user = await UserRepository.get_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    await UserRepository.delete(db, user)
    await db.commit()
