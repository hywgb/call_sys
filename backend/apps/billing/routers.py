"""
Billing Management API Routes
"""
from fastapi import APIRouter

router = APIRouter()

@router.get("/")
async def list_billing_records():
    """List billing records - placeholder"""
    return {"message": "Billing management endpoints - coming soon"}

@router.get("/packages")
async def list_packages():
    """List packages - placeholder"""
    return {"message": "Package management endpoint - coming soon"}