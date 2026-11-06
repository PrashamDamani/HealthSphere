"""
HealthSphere 2.0 - Core Package
"""
from app.core.config import settings, get_settings
from app.core.database import (
    get_db,
    get_db_manager,
    init_database,
    close_database,
    SQLiteCompatibleJSONB,
    SQLiteCompatibleArray,
)
from app.core.security import (
    get_security_manager,
    hash_password,
    verify_password,
    get_password_hash,
    create_access_token,
    create_refresh_token,
    decode_token,
    blacklist_token,
    is_token_blacklisted,
    generate_verification_token,
    verify_verification_token,
    create_password_reset_token,
    verify_password_reset_token,
    TokenData,
    TokenType,
)
from app.core.logging import configure_logging, get_logger, get_audit_logger, AuditLogger

__all__ = [
    "settings",
    "get_settings",
    "get_db",
    "get_db_manager",
    "init_database",
    "close_database",
    "SQLiteCompatibleJSONB",
    "get_security_manager",
    "hash_password",
    "verify_password",
    "get_password_hash",
    "create_access_token",
    "create_refresh_token",
    "decode_token",
    "blacklist_token",
    "is_token_blacklisted",
    "generate_verification_token",
    "verify_verification_token",
    "create_password_reset_token",
    "verify_password_reset_token",
    "TokenData",
    "TokenType",
    "configure_logging",
    "get_logger",
    "get_audit_logger",
    "AuditLogger",
]