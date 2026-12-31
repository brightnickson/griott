"""API v1 module"""
from fastapi import APIRouter
from app.api.v1.endpoints import auth, searches, leads, exports, users, sources, dashboard

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["authentication"])
api_router.include_router(searches.router, prefix="/searches", tags=["searches"])
api_router.include_router(leads.router, prefix="/leads", tags=["leads"])
api_router.include_router(exports.router, prefix="/exports", tags=["exports"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(sources.router, prefix="/sources", tags=["sources"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["dashboard"])
