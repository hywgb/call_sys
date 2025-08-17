"""
Account Management Schemas
"""
from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional, List
from datetime import datetime
from decimal import Decimal

from backend.apps.accounts.models import UserRole, UserStatus


# Base schemas
class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    full_name: str = Field(..., min_length=1, max_length=100)
    phone: Optional[str] = Field(None, max_length=20)
    address: Optional[str] = None
    company: Optional[str] = Field(None, max_length=100)


class UserCreate(UserBase):
    password: str = Field(..., min_length=6, max_length=100)
    role: Optional[UserRole] = UserRole.USER
    
    @validator('password')
    def validate_password(cls, v):
        if len(v) < 6:
            raise ValueError('Password must be at least 6 characters long')
        return v


class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=1, max_length=100)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=20)
    address: Optional[str] = None
    company: Optional[str] = Field(None, max_length=100)
    status: Optional[UserStatus] = None


class UserResponse(UserBase):
    id: int
    role: UserRole
    status: UserStatus
    is_verified: bool
    balance: Decimal
    credit_limit: Decimal
    currency: str
    created_at: datetime
    updated_at: Optional[datetime]
    last_login: Optional[datetime]
    
    class Config:
        from_attributes = True


class UserListResponse(BaseModel):
    users: List[UserResponse]
    total: int
    page: int
    per_page: int


# Authentication schemas
class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1)
    password: str = Field(..., min_length=1)


class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=6, max_length=100)
    
    @validator('new_password')
    def validate_new_password(cls, v):
        if len(v) < 6:
            raise ValueError('Password must be at least 6 characters long')
        return v


class ResetPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordConfirm(BaseModel):
    token: str
    new_password: str = Field(..., min_length=6, max_length=100)


# User preferences schemas
class UserPreferencesBase(BaseModel):
    language: Optional[str] = Field("en", max_length=5)
    timezone: Optional[str] = Field("UTC", max_length=50)
    theme: Optional[str] = Field("light", max_length=20)
    email_notifications: Optional[bool] = True
    sms_notifications: Optional[bool] = False
    call_notifications: Optional[bool] = True
    auto_answer: Optional[bool] = False
    call_forwarding: Optional[bool] = False
    call_forwarding_number: Optional[str] = Field(None, max_length=20)


class UserPreferencesUpdate(UserPreferencesBase):
    pass


class UserPreferencesResponse(UserPreferencesBase):
    id: int
    user_id: int
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True


# Balance and billing schemas
class BalanceUpdate(BaseModel):
    amount: Decimal = Field(..., gt=0, decimal_places=4)
    description: Optional[str] = None


class BalanceResponse(BaseModel):
    balance: Decimal
    credit_limit: Decimal
    currency: str
    last_updated: datetime


# User statistics
class UserStats(BaseModel):
    total_calls: int
    total_minutes: int
    total_spent: Decimal
    average_call_duration: float
    last_call_date: Optional[datetime]
    
    class Config:
        from_attributes = True