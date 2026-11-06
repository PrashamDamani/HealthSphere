"""
HealthSphere 2.0 - Logging Configuration
Structured logging with structlog and JSON output for production.
"""
import sys
import logging
from typing import Any, Dict
import structlog
from structlog.types import EventDict, WrappedLogger

from app.core.config import get_settings, Settings


def add_app_context(logger: WrappedLogger, method_name: str, event_dict: EventDict) -> EventDict:
    """Add application context to all log entries."""
    event_dict["app"] = "healthsphere"
    event_dict["version"] = "2.0.0"
    return event_dict


def add_timestamp(logger: WrappedLogger, method_name: str, event_dict: EventDict) -> EventDict:
    """Add ISO timestamp to log entries."""
    from datetime import datetime, timezone
    event_dict["timestamp"] = datetime.now(timezone.utc).isoformat()
    return event_dict


def sanitize_secrets(logger: WrappedLogger, method_name: str, event_dict: EventDict) -> EventDict:
    """Remove sensitive fields from log entries."""
    sensitive_keys = {
        "password", "token", "secret", "api_key", "apikey",
        "authorization", "cookie", "session", "csrf",
        "credit_card", "ssn", "dob", "date_of_birth"
    }
    for key in list(event_dict.keys()):
        if any(sensitive in key.lower() for sensitive in sensitive_keys):
            event_dict[key] = "***REDACTED***"
    return event_dict


def configure_logging(settings: Settings) -> None:
    """Configure structlog for the application."""

    # Standard library logging configuration
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, settings.LOG_LEVEL),
    )

    # Configure structlog
    processors = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.filter_by_level,
        add_app_context,
        add_timestamp,
        sanitize_secrets,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
    ]

    if settings.LOG_FORMAT == "json":
        processors.append(structlog.processors.JSONRenderer())
    else:
        processors.append(structlog.dev.ConsoleRenderer(colors=True))

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str = None) -> structlog.stdlib.BoundLogger:
    """Get a configured logger instance."""
    return structlog.get_logger(name)


class AuditLogger:
    """Specialized logger for audit events."""

    def __init__(self):
        self.logger = get_logger("audit")

    def log(
        self,
        user_id: int,
        action: str,
        resource_type: str,
        resource_id: str | int,
        ip_address: str = None,
        user_agent: str = None,
        success: bool = True,
        details: Dict[str, Any] = None,
    ) -> None:
        """Log an audit event."""
        self.logger.info(
            "audit_event",
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=str(resource_id),
            ip_address=ip_address,
            user_agent=user_agent,
            success=success,
            details=details or {},
        )

    def log_access(
        self,
        user_id: int,
        resource_type: str,
        resource_id: str | int,
        ip_address: str = None,
        granted: bool = True,
    ) -> None:
        """Log a resource access event."""
        self.log(
            user_id=user_id,
            action="access",
            resource_type=resource_type,
            resource_id=resource_id,
            ip_address=ip_address,
            success=granted,
        )

    def log_modification(
        self,
        user_id: int,
        action: str,
        resource_type: str,
        resource_id: str | int,
        ip_address: str = None,
        changes: Dict[str, Any] = None,
    ) -> None:
        """Log a resource modification event."""
        self.log(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            ip_address=ip_address,
            details={"changes": changes} if changes else None,
        )

    def log_security_event(
        self,
        user_id: int | None,
        event_type: str,
        ip_address: str = None,
        user_agent: str = None,
        details: Dict[str, Any] = None,
    ) -> None:
        """Log a security-related event."""
        self.logger.warning(
            "security_event",
            user_id=user_id,
            event_type=event_type,
            ip_address=ip_address,
            user_agent=user_agent,
            details=details or {},
        )


# Global audit logger instance
_audit_logger: AuditLogger = None


def get_audit_logger() -> AuditLogger:
    """Get the global audit logger."""
    global _audit_logger
    if _audit_logger is None:
        _audit_logger = AuditLogger()
    return _audit_logger