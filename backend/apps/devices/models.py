"""
Device Management Models
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, Enum, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from backend.core.database import Base


class DeviceType(str, enum.Enum):
    """Device type enumeration"""
    SIP_PHONE = "sip_phone"
    SOFTPHONE = "softphone"
    GATEWAY = "gateway"
    TRUNK = "trunk"
    IVR = "ivr"


class DeviceStatus(str, enum.Enum):
    """Device status enumeration"""
    ONLINE = "online"
    OFFLINE = "offline"
    BUSY = "busy"
    RINGING = "ringing"
    UNAVAILABLE = "unavailable"
    MAINTENANCE = "maintenance"


class Device(Base):
    """Device model for SIP phones, gateways, etc."""
    __tablename__ = "devices"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Device identification
    name = Column(String(100), nullable=False)
    device_type = Column(Enum(DeviceType), nullable=False)
    sip_username = Column(String(50), unique=True, nullable=False, index=True)
    sip_password = Column(String(255), nullable=False)
    sip_domain = Column(String(255), nullable=False)
    
    # Device configuration
    display_name = Column(String(100))
    description = Column(Text)
    mac_address = Column(String(17))  # MAC address format: XX:XX:XX:XX:XX:XX
    ip_address = Column(String(45))  # Support IPv6
    port = Column(Integer, default=5060)
    
    # Status and capabilities
    status = Column(Enum(DeviceStatus), default=DeviceStatus.OFFLINE, nullable=False)
    is_enabled = Column(Boolean, default=True, nullable=False)
    max_concurrent_calls = Column(Integer, default=1)
    
    # SIP configuration
    transport = Column(String(10), default="UDP")  # UDP, TCP, TLS
    codec_preferences = Column(Text)  # JSON string of preferred codecs
    dtmf_mode = Column(String(20), default="rfc2833")
    
    # Registration info
    last_registration = Column(DateTime(timezone=True))
    registration_expires = Column(Integer, default=3600)  # seconds
    user_agent = Column(String(255))
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="devices")
    call_records = relationship("CallRecord", back_populates="device")
    
    def __repr__(self):
        return f"<Device(id={self.id}, sip_username='{self.sip_username}', type='{self.device_type}')>"


class Gateway(Base):
    """Gateway model for call routing"""
    __tablename__ = "gateways"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Gateway identification
    name = Column(String(100), nullable=False)
    description = Column(Text)
    
    # Connection details
    host = Column(String(255), nullable=False)
    port = Column(Integer, default=5060, nullable=False)
    transport = Column(String(10), default="UDP")  # UDP, TCP, TLS
    
    # Authentication
    username = Column(String(100))
    password = Column(String(255))
    realm = Column(String(255))
    
    # Routing configuration
    prefix = Column(String(20))  # Dial prefix for this gateway
    priority = Column(Integer, default=1)  # Lower number = higher priority
    weight = Column(Integer, default=1)  # For load balancing
    
    # Capacity and limits
    max_concurrent_calls = Column(Integer, default=100)
    current_calls = Column(Integer, default=0)
    
    # Status
    is_enabled = Column(Boolean, default=True, nullable=False)
    status = Column(Enum(DeviceStatus), default=DeviceStatus.OFFLINE, nullable=False)
    last_heartbeat = Column(DateTime(timezone=True))
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    routes = relationship("Route", back_populates="gateway")
    
    def __repr__(self):
        return f"<Gateway(id={self.id}, name='{self.name}', host='{self.host}')>"


class Route(Base):
    """Call routing rules"""
    __tablename__ = "routes"
    
    id = Column(Integer, primary_key=True, index=True)
    gateway_id = Column(Integer, ForeignKey("gateways.id"), nullable=False, index=True)
    
    # Route configuration
    name = Column(String(100), nullable=False)
    pattern = Column(String(100), nullable=False)  # Regex pattern for matching numbers
    replacement = Column(String(100))  # Number transformation rule
    
    # Route properties
    priority = Column(Integer, default=1)
    is_enabled = Column(Boolean, default=True, nullable=False)
    description = Column(Text)
    
    # Time-based routing
    time_restrictions = Column(Text)  # JSON string for time-based rules
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    gateway = relationship("Gateway", back_populates="routes")
    
    def __repr__(self):
        return f"<Route(id={self.id}, name='{self.name}', pattern='{self.pattern}')>"