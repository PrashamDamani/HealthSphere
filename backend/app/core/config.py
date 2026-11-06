"""
HealthSphere 2.0 - Configuration Management
Centralized settings via Pydantic Settings with environment variable support.
"""
import os
from pathlib import Path
from typing import List, Optional
from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic_extra_types.color import Color


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    APP_NAME: str = "HealthSphere 2.0"
    APP_VERSION: str = "2.0.0"
    ENVIRONMENT: str = Field(default="development", pattern="^(development|staging|production)$")
    DEBUG: bool = True
    API_PREFIX: str = "/api"
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Security
    SECRET_KEY: str = Field(default="", min_length=32)
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    PASSWORD_MIN_LENGTH: int = 12
    PASSWORD_MAX_LENGTH: int = 128
    ARGON2_TIME_COST: int = 3
    ARGON2_MEMORY_COST: int = 65536
    ARGON2_PARALLELISM: int = 4

    # Database
    DATABASE_URL: str = Field(default="sqlite+aiosqlite:///./healthsphere_dev.db")
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20
    DATABASE_POOL_TIMEOUT: int = 30
    DATABASE_ECHO: bool = False

    @property
    def is_postgresql(self) -> bool:
        """Check if using PostgreSQL database."""
        return self.DATABASE_URL.startswith("postgresql")

    @property
    def is_sqlite(self) -> bool:
        """Check if using SQLite database."""
        return self.DATABASE_URL.startswith("sqlite")

    # CORS
    CORS_ORIGINS: List[str] = Field(default=["http://localhost:3000", "http://localhost:8000"])
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: List[str] = Field(default=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
    CORS_ALLOW_HEADERS: List[str] = Field(default=["*"])

    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW_SECONDS: int = 60
    AUTH_RATE_LIMIT_REQUESTS: int = 5
    AUTH_RATE_LIMIT_WINDOW_SECONDS: int = 60

    # Email (SMTP)
    SMTP_HOST: str = Field(default="")
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = Field(default="")
    SMTP_PASSWORD: str = Field(default="")
    SMTP_USE_TLS: bool = True
    SMTP_FROM_EMAIL: str = Field(default="noreply@healthsphere.local")
    SMTP_FROM_NAME: str = "HealthSphere"
    EMAIL_VERIFICATION_ENABLED: bool = False
    EMAIL_VERIFICATION_EXPIRE_HOURS: int = 24
    PASSWORD_RESET_EXPIRE_HOURS: int = 2

    # Frontend URL (for email links)
    FRONTEND_URL: str = Field(default="http://localhost:8000")

    # File Storage
    STORAGE_PATH: str = Field(default="./storage")
    STORAGE_MAX_FILE_SIZE_MB: int = 10
    STORAGE_ALLOWED_MIME_TYPES: List[str] = Field(default=[
        "image/jpeg", "image/png", "image/webp", "image/tiff",
        "application/pdf", "text/plain"
    ])
    STORAGE_ENCRYPTION_ENABLED: bool = True
    STORAGE_ENCRYPTION_KEY: str = Field(default="development-only-storage-key-not-for-production-please-change", min_length=32)

    # OCR
    OCR_ENABLED: bool = True
    OCR_LANGUAGE: str = "eng"
    OCR_DPI: int = 300
    TESSERACT_CMD: Optional[str] = None

    # AI (Optional)
    AI_ENABLED: bool = False
    AI_PROVIDER: str = Field(default="openai", pattern="^(openai|anthropic|local)$")
    AI_API_KEY: str = Field(default="")
    AI_MODEL: str = Field(default="gpt-4o-mini")
    AI_MAX_TOKENS: int = 2000
    AI_TEMPERATURE: float = 0.3

    # Notifications
    NOTIFICATION_SCHEDULER_ENABLED: bool = True
    WEB_PUSH_ENABLED: bool = False
    VAPID_PUBLIC_KEY: str = Field(default="")
    VAPID_PRIVATE_KEY: str = Field(default="")
    VAPID_CLAIMS_EMAIL: str = Field(default="admin@healthsphere.local")

    # Logging
    LOG_LEVEL: str = Field(default="INFO", pattern="^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$")
    LOG_FORMAT: str = Field(default="json", pattern="^(json|console)$")
    LOG_FILE: Optional[str] = None

    # Health Checks
    HEALTH_CHECK_ENABLED: bool = True
    HEALTH_CHECK_DATABASE: bool = True

    # Backup
    BACKUP_ENABLED: bool = False
    BACKUP_SCHEDULE_CRON: str = "0 2 * * *"  # Daily at 2 AM
    BACKUP_RETENTION_DAYS: int = 30
    BACKUP_STORAGE_PATH: str = "./backups"

    # Data Protection (DPDP Alignment)
    DATA_RETENTION_DAYS: int = 2555  # 7 years default
    DATA_EXPORT_FORMATS: List[str] = Field(default=["json"])
    CONSENT_VERSION: str = "1.0"


    @model_validator(mode="after")
    def validate_production_configuration(self):
        """Fail fast on production settings that would expose account or health data."""
        if self.ENVIRONMENT == "production":
            if self.DEBUG:
                raise ValueError("DEBUG must be false in production.")
            if len(self.SECRET_KEY) < 32 or self.SECRET_KEY.startswith("REPLACE_"):
                raise ValueError("Set SECRET_KEY to a unique random value of at least 32 characters.")
            if (
                len(self.STORAGE_ENCRYPTION_KEY) < 32
                or self.STORAGE_ENCRYPTION_KEY.startswith("REPLACE_")
                or self.STORAGE_ENCRYPTION_KEY == "development-only-storage-key-not-for-production-please-change"
            ):
                raise ValueError("Set STORAGE_ENCRYPTION_KEY to a separate random value of at least 32 characters.")
            if self.SECRET_KEY == self.STORAGE_ENCRYPTION_KEY:
                raise ValueError("SECRET_KEY and STORAGE_ENCRYPTION_KEY must be different values.")
            if not self.STORAGE_ENCRYPTION_ENABLED:
                raise ValueError("File encryption at rest must remain enabled in production.")
            if not self.EMAIL_VERIFICATION_ENABLED:
                raise ValueError("Enable EMAIL_VERIFICATION_ENABLED in production.")
            if not (self.SMTP_HOST and self.SMTP_USERNAME and self.SMTP_PASSWORD):
                raise ValueError("Configure SMTP_HOST, SMTP_USERNAME and SMTP_PASSWORD in production.")
            if not self.SMTP_FROM_EMAIL or self.SMTP_FROM_EMAIL.endswith("@example.com"):
                raise ValueError("Set SMTP_FROM_EMAIL to an address on your verified sending domain.")
            if not self.FRONTEND_URL.startswith("https://"):
                raise ValueError("FRONTEND_URL must use HTTPS in production.")
            if "*" in self.CORS_ORIGINS or any(not origin.startswith("https://") for origin in self.CORS_ORIGINS):
                raise ValueError("Production CORS_ORIGINS must contain only explicit HTTPS origins.")
        return self

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: str | List[str]) -> List[str]:
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v

    @field_validator("STORAGE_ALLOWED_MIME_TYPES", mode="before")
    @classmethod
    def parse_mime_types(cls, v: str | List[str]) -> List[str]:
        if isinstance(v, str):
            return [mt.strip() for mt in v.split(",")]
        return v

    @field_validator("DATA_EXPORT_FORMATS", mode="before")
    @classmethod
    def parse_export_formats(cls, v: str | List[str]) -> List[str]:
        if isinstance(v, str):
            return [fmt.strip() for fmt in v.split(",")]
        return v

    @property
    def storage_path(self) -> Path:
        """Resolved storage path."""
        path = Path(self.STORAGE_PATH).resolve()
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def backup_path(self) -> Path:
        """Resolved backup path."""
        path = Path(self.BACKUP_STORAGE_PATH).resolve()
        path.mkdir(parents=True, exist_ok=True)
        return path


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Dependency injection for settings."""
    return settings