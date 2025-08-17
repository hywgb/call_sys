"""
Billing and Package Management Models
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Numeric, Text, Enum, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from backend.core.database import Base


class BillingMode(str, enum.Enum):
    """Billing mode enumeration"""
    PREPAID = "prepaid"
    POSTPAID = "postpaid"
    HYBRID = "hybrid"


class TransactionType(str, enum.Enum):
    """Transaction type enumeration"""
    CHARGE = "charge"
    REFUND = "refund"
    TOPUP = "topup"
    ADJUSTMENT = "adjustment"
    BONUS = "bonus"


class TransactionStatus(str, enum.Enum):
    """Transaction status enumeration"""
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class RateTable(Base):
    """Rate table for call pricing"""
    __tablename__ = "rate_tables"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True)
    description = Column(Text)
    
    # Rate properties
    currency = Column(String(3), default="USD", nullable=False)
    is_default = Column(Boolean, default=False, nullable=False)
    is_enabled = Column(Boolean, default=True, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    rates = relationship("Rate", back_populates="rate_table")
    packages = relationship("Package", back_populates="rate_table")
    
    def __repr__(self):
        return f"<RateTable(id={self.id}, name='{self.name}')>"


class Rate(Base):
    """Individual rate for specific destinations"""
    __tablename__ = "rates"
    
    id = Column(Integer, primary_key=True, index=True)
    rate_table_id = Column(Integer, ForeignKey("rate_tables.id"), nullable=False, index=True)
    
    # Destination
    prefix = Column(String(20), nullable=False, index=True)
    destination = Column(String(100), nullable=False)
    country_code = Column(String(3))
    
    # Pricing
    connection_fee = Column(Numeric(precision=10, scale=4), default=0.0000)
    per_minute_rate = Column(Numeric(precision=10, scale=4), nullable=False)
    minimum_duration = Column(Integer, default=0)  # seconds
    billing_increment = Column(Integer, default=60)  # seconds
    
    # Time-based pricing
    peak_rate = Column(Numeric(precision=10, scale=4))
    off_peak_rate = Column(Numeric(precision=10, scale=4))
    weekend_rate = Column(Numeric(precision=10, scale=4))
    
    # Status
    is_enabled = Column(Boolean, default=True, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    rate_table = relationship("RateTable", back_populates="rates")
    
    def __repr__(self):
        return f"<Rate(id={self.id}, prefix='{self.prefix}', rate={self.per_minute_rate})>"


class Package(Base):
    """Service packages for users"""
    __tablename__ = "packages"
    
    id = Column(Integer, primary_key=True, index=True)
    rate_table_id = Column(Integer, ForeignKey("rate_tables.id"), nullable=False, index=True)
    
    # Package details
    name = Column(String(100), nullable=False)
    description = Column(Text)
    
    # Package type and pricing
    billing_mode = Column(Enum(BillingMode), default=BillingMode.PREPAID, nullable=False)
    monthly_fee = Column(Numeric(precision=10, scale=4), default=0.0000)
    setup_fee = Column(Numeric(precision=10, scale=4), default=0.0000)
    
    # Included allowances
    included_minutes = Column(Integer, default=0)  # Free minutes per month
    included_calls = Column(Integer, default=0)    # Free calls per month
    
    # Limits
    max_concurrent_calls = Column(Integer, default=1)
    max_monthly_spend = Column(Numeric(precision=10, scale=4))
    
    # Features
    features = Column(Text)  # JSON string of included features
    
    # Status
    is_enabled = Column(Boolean, default=True, nullable=False)
    is_visible = Column(Boolean, default=True, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    rate_table = relationship("RateTable", back_populates="packages")
    subscriptions = relationship("UserPackage", back_populates="package")
    
    def __repr__(self):
        return f"<Package(id={self.id}, name='{self.name}', fee={self.monthly_fee})>"


class UserPackage(Base):
    """User package subscriptions"""
    __tablename__ = "user_packages"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    package_id = Column(Integer, ForeignKey("packages.id"), nullable=False, index=True)
    
    # Subscription details
    is_active = Column(Boolean, default=True, nullable=False)
    auto_renew = Column(Boolean, default=True, nullable=False)
    
    # Usage tracking
    minutes_used = Column(Integer, default=0)
    calls_made = Column(Integer, default=0)
    monthly_spend = Column(Numeric(precision=10, scale=4), default=0.0000)
    
    # Billing cycle
    billing_cycle_start = Column(DateTime(timezone=True), nullable=False)
    billing_cycle_end = Column(DateTime(timezone=True), nullable=False)
    next_billing_date = Column(DateTime(timezone=True), nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    package = relationship("Package", back_populates="subscriptions")
    
    def __repr__(self):
        return f"<UserPackage(id={self.id}, user_id={self.user_id}, package_id={self.package_id})>"


class BillingRecord(Base):
    """Billing transaction records"""
    __tablename__ = "billing_records"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    call_record_id = Column(Integer, ForeignKey("call_records.id"), index=True)
    
    # Transaction details
    transaction_type = Column(Enum(TransactionType), nullable=False)
    status = Column(Enum(TransactionStatus), default=TransactionStatus.PENDING, nullable=False)
    
    # Amounts
    amount = Column(Numeric(precision=10, scale=4), nullable=False)
    currency = Column(String(3), default="USD", nullable=False)
    balance_before = Column(Numeric(precision=10, scale=4), nullable=False)
    balance_after = Column(Numeric(precision=10, scale=4), nullable=False)
    
    # Description and reference
    description = Column(Text)
    reference = Column(String(100))
    external_reference = Column(String(100))
    
    # Call-specific billing info
    destination = Column(String(100))
    duration = Column(Integer)  # seconds
    rate_used = Column(Numeric(precision=10, scale=4))
    
    # Payment method (for top-ups)
    payment_method = Column(String(50))
    payment_gateway = Column(String(50))
    gateway_transaction_id = Column(String(100))
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    processed_at = Column(DateTime(timezone=True))
    
    # Relationships
    user = relationship("User", back_populates="billing_records")
    
    def __repr__(self):
        return f"<BillingRecord(id={self.id}, user_id={self.user_id}, type='{self.transaction_type}', amount={self.amount})>"


class Invoice(Base):
    """Invoice model for postpaid billing"""
    __tablename__ = "invoices"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Invoice details
    invoice_number = Column(String(50), unique=True, nullable=False, index=True)
    billing_period_start = Column(DateTime(timezone=True), nullable=False)
    billing_period_end = Column(DateTime(timezone=True), nullable=False)
    
    # Amounts
    subtotal = Column(Numeric(precision=10, scale=4), nullable=False)
    tax_amount = Column(Numeric(precision=10, scale=4), default=0.0000)
    total_amount = Column(Numeric(precision=10, scale=4), nullable=False)
    currency = Column(String(3), default="USD", nullable=False)
    
    # Payment status
    is_paid = Column(Boolean, default=False, nullable=False)
    payment_due_date = Column(DateTime(timezone=True), nullable=False)
    paid_date = Column(DateTime(timezone=True))
    
    # Invoice file
    pdf_file_path = Column(String(500))
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<Invoice(id={self.id}, number='{self.invoice_number}', total={self.total_amount})>"