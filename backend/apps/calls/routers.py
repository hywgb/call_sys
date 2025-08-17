"""
Call Management API Routes
"""
from fastapi import APIRouter

router = APIRouter()

@router.get("/")
async def list_calls():
    """List calls - placeholder"""
    return {"message": "Call management endpoints - coming soon"}

@router.get("/active")
async def list_active_calls():
    """List active calls - placeholder"""
    return {"message": "Active calls endpoint - coming soon"}