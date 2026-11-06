"""
HealthSphere 2.0 - Security Utilities
Password hashing (Argon2id), JWT tokens, and cryptographic helpers.
"""
import secrets
import hashlib
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Optional, Dict, Any, List
from passlib.context import CryptContext
from jose import jwt, JWTError
from pydantic import BaseModel

from app.core.config import get_settings, Settings


class TokenType(str, Enum):
    """Token type enumeration."""
    ACCESS = "access"
    REFRESH = "refresh"
    EMAIL_VERIFICATION = "email_verification"
    PASSWORD_RESET = "password_reset"


class TokenData(BaseModel):
    """JWT token payload."""
    sub: str  # user_id
    email: str
    role: str
    type: str  # "access" or "refresh"
    exp: int
    iat: int
    jti: str  # unique token identifier


class SecurityManager:
    """Centralized security operations."""

    def __init__(self, settings: Settings):
        self.settings = settings

        # Argon2id password hashing context
        self.pwd_context = CryptContext(
            schemes=["argon2"],
            deprecated="auto",
            argon2__time_cost=settings.ARGON2_TIME_COST,
            argon2__memory_cost=settings.ARGON2_MEMORY_COST,
            argon2__parallelism=settings.ARGON2_PARALLELISM,
            argon2__hash_len=32,
            argon2__salt_size=16,
        )

        # Token blacklist (in production, use Redis)
        self._token_blacklist: set[str] = set()

    def hash_password(self, password: str) -> str:
        """Hash a password using Argon2id."""
        return self.pwd_context.hash(password)

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash."""
        return self.pwd_context.verify(plain_password, hashed_password)

    def generate_token_id(self) -> str:
        """Generate a cryptographically secure token ID."""
        return secrets.token_urlsafe(32)

    def create_access_token(
        self,
        user_id: int,
        email: str,
        role: str,
        expires_delta: Optional[timedelta] = None,
    ) -> str:
        """Create a short-lived JWT access token."""
        if expires_delta:
            expire = datetime.now(timezone.utc) + expires_delta
        else:
            expire = datetime.now(timezone.utc) + timedelta(
                minutes=self.settings.ACCESS_TOKEN_EXPIRE_MINUTES
            )

        now = datetime.now(timezone.utc)
        jti = self.generate_token_id()

        payload = {
            "sub": str(user_id),
            "email": email,
            "role": role,
            "type": TokenType.ACCESS.value,
            "exp": int(expire.timestamp()),
            "iat": int(now.timestamp()),
            "jti": jti,
        }

        return jwt.encode(payload, self.settings.SECRET_KEY, algorithm=self.settings.JWT_ALGORITHM)

    def create_refresh_token(
        self,
        user_id: int,
        email: str,
        role: str,
        expires_delta: Optional[timedelta] = None,
    ) -> str:
        """Create a long-lived JWT refresh token."""
        if expires_delta:
            expire = datetime.now(timezone.utc) + expires_delta
        else:
            expire = datetime.now(timezone.utc) + timedelta(
                days=self.settings.REFRESH_TOKEN_EXPIRE_DAYS
            )

        now = datetime.now(timezone.utc)
        jti = self.generate_token_id()

        payload = {
            "sub": str(user_id),
            "email": email,
            "role": role,
            "type": TokenType.REFRESH.value,
            "exp": int(expire.timestamp()),
            "iat": int(now.timestamp()),
            "jti": jti,
        }

        return jwt.encode(payload, self.settings.SECRET_KEY, algorithm=self.settings.JWT_ALGORITHM)

    def decode_token(self, token: str, token_type: TokenType = TokenType.ACCESS) -> Optional[TokenData]:
        """Decode and validate a JWT token."""
        try:
            payload = jwt.decode(
                token,
                self.settings.SECRET_KEY,
                algorithms=[self.settings.JWT_ALGORITHM],
                options={"verify_aud": False},
            )

            # Verify token type
            if payload.get("type") != token_type.value:
                return None

            # Check if token is blacklisted
            jti = payload.get("jti")
            if jti and jti in self._token_blacklist:
                return None

            return TokenData(**payload)
        except JWTError:
            return None

    def is_token_blacklisted(self, token: str) -> bool:
        """Check if a token is blacklisted."""
        try:
            payload = jwt.decode(
                token,
                self.settings.SECRET_KEY,
                algorithms=[self.settings.JWT_ALGORITHM],
                options={"verify_exp": False, "verify_aud": False},
            )
            jti = payload.get("jti")
            return jti in self._token_blacklist if jti else False
        except JWTError:
            return True  # Treat invalid tokens as blacklisted

    def blacklist_token(self, token: str) -> bool:
        """Add a token to the blacklist (logout/revocation)."""
        try:
            payload = jwt.decode(
                token,
                self.settings.SECRET_KEY,
                algorithms=[self.settings.JWT_ALGORITHM],
                options={"verify_exp": False, "verify_aud": False},
            )
            jti = payload.get("jti")
            if jti:
                self._token_blacklist.add(jti)
                return True
        except JWTError:
            pass
        return False

    def create_email_verification_token(self, user_id: int, email: str) -> str:
        """Create a token for email verification."""
        expire = datetime.now(timezone.utc) + timedelta(
            hours=self.settings.EMAIL_VERIFICATION_EXPIRE_HOURS
        )
        payload = {
            "sub": str(user_id),
            "email": email,
            "type": TokenType.EMAIL_VERIFICATION.value,
            "exp": int(expire.timestamp()),
            "iat": int(datetime.now(timezone.utc).timestamp()),
            "jti": self.generate_token_id(),
        }
        return jwt.encode(payload, self.settings.SECRET_KEY, algorithm=self.settings.JWT_ALGORITHM)

    def create_password_reset_token(self, user_id: int, email: str) -> str:
        """Create a token for password reset."""
        expire = datetime.now(timezone.utc) + timedelta(
            hours=self.settings.PASSWORD_RESET_EXPIRE_HOURS
        )
        payload = {
            "sub": str(user_id),
            "email": email,
            "type": TokenType.PASSWORD_RESET.value,
            "exp": int(expire.timestamp()),
            "iat": int(datetime.now(timezone.utc).timestamp()),
            "jti": self.generate_token_id(),
        }
        return jwt.encode(payload, self.settings.SECRET_KEY, algorithm=self.settings.JWT_ALGORITHM)

    def verify_email_verification_token(self, token: str) -> Optional[TokenData]:
        """Verify an email verification token."""
        return self.decode_token(token, TokenType.EMAIL_VERIFICATION)

    def verify_password_reset_token(self, token: str) -> Optional[TokenData]:
        """Verify a password reset token."""
        return self.decode_token(token, TokenType.PASSWORD_RESET)

    def generate_secure_random_string(self, length: int = 32) -> str:
        """Generate a cryptographically secure random string."""
        return secrets.token_urlsafe(length)

    def hash_token(self, token: str) -> str:
        """Hash a token for storage (e.g., refresh tokens in DB)."""
        return hashlib.sha256(token.encode()).hexdigest()

    def verify_token_hash(self, token: str, token_hash: str) -> bool:
        """Verify a token against its hash."""
        return secrets.compare_digest(self.hash_token(token), token_hash)


# Global security manager instance
_security_manager: Optional[SecurityManager] = None


def get_security_manager() -> SecurityManager:
    """Get or create the global security manager."""
    global _security_manager
    if _security_manager is None:
        _security_manager = SecurityManager(get_settings())
    return _security_manager


# Convenience functions for direct use
def hash_password(password: str) -> str:
    return get_security_manager().hash_password(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return get_security_manager().verify_password(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Alias for hash_password for compatibility."""
    return get_security_manager().hash_password(password)


def create_access_token(user_id: int, role: str, email: str) -> str:
    """Create an access token using the account's actual email address."""
    if not email:
        raise ValueError("An account email is required to create an access token")
    return get_security_manager().create_access_token(user_id, email, role)


def create_refresh_token(user_id: int, email: str) -> str:
    """Create a refresh token using the account's actual email address."""
    if not email:
        raise ValueError("An account email is required to create a refresh token")
    return get_security_manager().create_refresh_token(user_id, email, "patient")


def decode_token(token: str, token_type: TokenType = TokenType.ACCESS) -> Optional[TokenData]:
    return get_security_manager().decode_token(token, token_type)


def is_token_blacklisted(token: str) -> bool:
    return get_security_manager().is_token_blacklisted(token)


def blacklist_token(token: str) -> bool:
    return get_security_manager().blacklist_token(token)


def generate_verification_token(user_id: int, email: str) -> str:
    return get_security_manager().create_email_verification_token(user_id, email)


def create_password_reset_token(user_id: int, email: str) -> str:
    return get_security_manager().create_password_reset_token(user_id, email)


def verify_verification_token(token: str) -> Optional[TokenData]:
    return get_security_manager().verify_email_verification_token(token)


def verify_password_reset_token(token: str) -> Optional[TokenData]:
    return get_security_manager().verify_password_reset_token(token)