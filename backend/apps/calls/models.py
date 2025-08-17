"""
Call Management Models
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Numeric, Text, Enum, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum
from datetime import datetime

from backend.core.database import Base


class CallDirection(str, enum.Enum):
    """Call direction enumeration"""
    INBOUND = "inbound"
    OUTBOUND = "outbound"
    INTERNAL = "internal"


class CallStatus(str, enum.Enum):
    """Call status enumeration"""
    INITIATED = "initiated"
    RINGING = "ringing"
    ANSWERED = "answered"
    BUSY = "busy"
    NO_ANSWER = "no_answer"
    FAILED = "failed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class CallRecord(Base):
    """Call detail record (CDR) model"""
    __tablename__ = "call_records"
    
    id = Column(Integer, primary_key=True, index=True)
    call_id = Column(String(255), unique=True, nullable=False, index=True)
    
    # User and device info
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    device_id = Column(Integer, ForeignKey("devices.id"), index=True)
    
    # Call details
    caller_number = Column(String(50), nullable=False, index=True)
    called_number = Column(String(50), nullable=False, index=True)
    caller_name = Column(String(100))
    called_name = Column(String(100))
    
    # Call properties
    direction = Column(Enum(CallDirection), nullable=False)
    status = Column(Enum(CallStatus), nullable=False)
    
    # Timing
    start_time = Column(DateTime(timezone=True), nullable=False)
    answer_time = Column(DateTime(timezone=True))
    end_time = Column(DateTime(timezone=True))
    duration = Column(Integer, default=0)  # Total call duration in seconds
    billable_duration = Column(Integer, default=0)  # Billable duration in seconds
    
    # Technical details
    codec_used = Column(String(20))
    sip_call_id = Column(String(255))
    user_agent = Column(String(255))
    
    # Quality metrics
    mos_score = Column(Numeric(precision=3, scale=2))  # Mean Opinion Score
    packet_loss = Column(Numeric(precision=5, scale=2))  # Percentage
    jitter = Column(Numeric(precision=10, scale=2))  # milliseconds
    latency = Column(Numeric(precision=10, scale=2))  # milliseconds
    
    # Routing and gateway info
    gateway_used = Column(String(100))
    route_used = Column(String(100))
    termination_reason = Column(String(100))
    
    # Recording
    recording_file = Column(String(500))
    recording_duration = Column(Integer, default=0)
    
    # Billing
    cost = Column(Numeric(precision=10, scale=4), default=0.0000)
    rate = Column(Numeric(precision=10, scale=4), default=0.0000)
    currency = Column(String(3), default="USD")
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    user = relationship("User", back_populates="call_records")
    device = relationship("Device", back_populates="call_records")
    
    def __repr__(self):
        return f"<CallRecord(id={self.id}, call_id='{self.call_id}', status='{self.status}')>"


class ActiveCall(Base):
    """Active call tracking model"""
    __tablename__ = "active_calls"
    
    id = Column(Integer, primary_key=True, index=True)
    call_id = Column(String(255), unique=True, nullable=False, index=True)
    
    # Call participants
    caller_user_id = Column(Integer, ForeignKey("users.id"), index=True)
    called_user_id = Column(Integer, ForeignKey("users.id"), index=True)
    caller_device_id = Column(Integer, ForeignKey("devices.id"), index=True)
    called_device_id = Column(Integer, ForeignKey("devices.id"), index=True)
    
    # Call details
    caller_number = Column(String(50), nullable=False)
    called_number = Column(String(50), nullable=False)
    direction = Column(Enum(CallDirection), nullable=False)
    status = Column(Enum(CallStatus), nullable=False)
    
    # Session info
    sip_call_id = Column(String(255))
    dialog_id = Column(String(255))
    
    # Media info
    rtp_ip = Column(String(45))
    rtp_port = Column(Integer)
    codec = Column(String(20))
    
    # Timing
    start_time = Column(DateTime(timezone=True), nullable=False)
    last_update = Column(DateTime(timezone=True), server_default=func.now())
    
    # Quality monitoring (real-time)
    current_mos = Column(Numeric(precision=3, scale=2))
    current_packet_loss = Column(Numeric(precision=5, scale=2))
    current_jitter = Column(Numeric(precision=10, scale=2))
    
    def __repr__(self):
        return f"<ActiveCall(id={self.id}, call_id='{self.call_id}', status='{self.status}')>"


class CallQueue(Base):
    """Call queue model for managing call queues"""
    __tablename__ = "call_queues"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True)
    description = Column(Text)
    
    # Queue configuration
    max_wait_time = Column(Integer, default=300)  # seconds
    max_queue_size = Column(Integer, default=50)
    
    # Music on hold
    moh_file = Column(String(500))
    
    # Queue behavior
    strategy = Column(String(20), default="ring_all")  # ring_all, round_robin, least_recent
    timeout = Column(Integer, default=30)  # seconds to ring each agent
    
    # Status
    is_enabled = Column(Boolean, default=True, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    queue_members = relationship("QueueMember", back_populates="queue")
    
    def __repr__(self):
        return f"<CallQueue(id={self.id}, name='{self.name}')>"


class QueueMember(Base):
    """Queue member model for agents in call queues"""
    __tablename__ = "queue_members"
    
    id = Column(Integer, primary_key=True, index=True)
    queue_id = Column(Integer, ForeignKey("call_queues.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    device_id = Column(Integer, ForeignKey("devices.id"), nullable=False, index=True)
    
    # Member properties
    penalty = Column(Integer, default=0)  # Higher penalty = lower priority
    is_paused = Column(Boolean, default=False, nullable=False)
    
    # Statistics
    calls_taken = Column(Integer, default=0)
    last_call_time = Column(DateTime(timezone=True))
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    queue = relationship("CallQueue", back_populates="queue_members")
    
    def __repr__(self):
        return f"<QueueMember(id={self.id}, queue_id={self.queue_id}, user_id={self.user_id})>"