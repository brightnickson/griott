"""
Application Configuration
"""
from pydantic_settings import BaseSettings
from typing import List
import os


class Settings(BaseSettings):
    """Application settings"""
    
    # Application
    APP_NAME: str = "GRIOT"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    CREATE_TABLES: bool = False  # Set to True only for initial setup, use Alembic in production
    
    # API
    API_V1_PREFIX: str = "/api/v1"
    
    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:8000"]
    
    # Database
    DATABASE_URL: str = "postgresql+asyncpg://griot:griot_password@localhost:5432/griot"
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_HOST: str = ""
    REDIS_PORT: int = 6379
    
    # Security
    SECRET_KEY: str = "change-this-in-production-use-a-strong-secret-key"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    
    # Password hashing
    PASSWORD_BCRYPT_ROUNDS: int = 12
    
    # Crawling
    CRAWLER_USER_AGENT: str = "GRIOT-Bot/1.0 (+https://example.com/bot)"
    CRAWLER_REQUEST_TIMEOUT: int = 30
    CRAWLER_MAX_RETRIES: int = 3
    CRAWLER_CONCURRENT_REQUESTS: int = 16
    CRAWLER_DOWNLOAD_DELAY: float = 0.5
    CRAWLER_MAX_DEPTH: int = 2
    CRAWLER_MAX_PAGES_PER_DOMAIN: int = 50
    
    # SSRF Protection
    BLOCKED_IP_RANGES: List[str] = [
        "127.0.0.0/8",      # Loopback
        "10.0.0.0/8",       # Private Class A
        "172.16.0.0/12",    # Private Class B
        "192.168.0.0/16",   # Private Class C
        "169.254.169.254",  # Cloud metadata
    ]
    
    # Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"
    
    # AI Services (Optional)
    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""
    
    # External Search APIs (Optional)
    GOOGLE_SEARCH_API_KEY: str = ""
    GOOGLE_SEARCH_ENGINE_ID: str = ""
    BRAVE_SEARCH_API_KEY: str = ""
    BING_SEARCH_API_KEY: str = ""
    
    # File Storage
    EXPORTS_DIR: str = "/var/griot/exports"
    SOURCE_DOCUMENTS_DIR: str = "/var/griot/source_documents"
    
    # Data Retention (days)
    SOURCE_DOCUMENT_RETENTION_DAYS: int = 90
    AUDIT_LOG_RETENTION_DAYS: int = 365
    EXPORT_FILE_RETENTION_DAYS: int = 30
    
    class Config:
        env_file = ".env"
        case_sensitive = True

    @property
    def effective_redis_url(self) -> str:
        if self.REDIS_HOST:
            return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/0"
        return self.REDIS_URL

    @property
    def effective_celery_broker_url(self) -> str:
        if self.REDIS_HOST:
            return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/1"
        return self.CELERY_BROKER_URL

    @property
    def effective_celery_result_backend(self) -> str:
        if self.REDIS_HOST:
            return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/2"
        return self.CELERY_RESULT_BACKEND


settings = Settings()
