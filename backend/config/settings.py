"""
VoIP System Configuration Settings
"""
from pydantic_settings import BaseSettings
from typing import List, Optional
import os


class Settings(BaseSettings):
    """Application settings"""
    
    # Application
    APP_NAME: str = "VoIP System"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # Database
    DATABASE_URL: str = "postgresql://voip_user:voip_pass@localhost:5432/voip_system"
    DATABASE_ECHO: bool = False
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # Security
    SECRET_KEY: str = "your-secret-key-here"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    ALGORITHM: str = "HS256"
    
    # SIP Configuration
    SIP_DOMAIN: str = "localhost"
    SIP_PORT: int = 5060
    SIP_TRANSPORT: str = "UDP"  # UDP, TCP, TLS
    RTP_PORT_RANGE_START: int = 10000
    RTP_PORT_RANGE_END: int = 20000
    
    # Call Configuration
    MAX_CONCURRENT_CALLS: int = 5000
    MAX_CALL_DURATION: int = 7200  # 2 hours in seconds
    CALL_RECORDING_ENABLED: bool = True
    CALL_RECORDING_PATH: str = "/var/lib/voip/recordings"
    
    # Billing
    DEFAULT_CURRENCY: str = "USD"
    BILLING_PRECISION: int = 4
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "/var/log/voip/app.log"
    
    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000"]
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: List[str] = ["*"]
    CORS_ALLOW_HEADERS: List[str] = ["*"]
    
    # File Upload
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10MB
    UPLOAD_PATH: str = "/var/lib/voip/uploads"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()