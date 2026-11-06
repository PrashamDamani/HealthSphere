"""Secure local storage for uploaded health documents.

Files are stored outside the web root under random names. Encryption at rest is
applied when STORAGE_ENCRYPTION_ENABLED is enabled.
"""
from __future__ import annotations

import base64
import hashlib
import mimetypes
import os
import re
import uuid
from pathlib import Path
from typing import Tuple

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings

settings = get_settings()

ALLOWED_EXTENSIONS = {
    ".pdf": "application/pdf",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".tif": "image/tiff",
    ".tiff": "image/tiff",
    ".txt": "text/plain",
}


class FileStorageError(ValueError):
    """Raised when a stored file cannot be validated or accessed."""


def _cipher() -> Fernet:
    secret = settings.STORAGE_ENCRYPTION_KEY or settings.SECRET_KEY
    if not secret or len(secret) < 32:
        raise FileStorageError(
            "File encryption is enabled but STORAGE_ENCRYPTION_KEY is not configured."
        )
    key = base64.urlsafe_b64encode(hashlib.sha256(secret.encode("utf-8")).digest())
    return Fernet(key)


def validate_upload(filename: str | None, content_type: str | None, content: bytes) -> Tuple[str, str]:
    """Validate extension, configured MIME type and basic file signature."""
    safe_name = Path(filename or "document").name
    extension = Path(safe_name).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise FileStorageError("Unsupported file type. Upload PDF, JPG, PNG, WEBP, TIFF or TXT files.")

    detected_type = ALLOWED_EXTENSIONS[extension]
    if detected_type not in settings.STORAGE_ALLOWED_MIME_TYPES:
        raise FileStorageError("This file type is not permitted by the server configuration.")
    if content_type and content_type not in (detected_type, "application/octet-stream"):
        raise FileStorageError("The uploaded file type does not match its file extension.")
    if not content:
        raise FileStorageError("The uploaded file is empty.")

    valid_signature = False
    if extension == ".pdf":
        valid_signature = content.startswith(b"%PDF-")
    elif extension in (".jpg", ".jpeg"):
        valid_signature = content.startswith(b"\xff\xd8\xff")
    elif extension == ".png":
        valid_signature = content.startswith(b"\x89PNG\r\n\x1a\n")
    elif extension == ".webp":
        valid_signature = content.startswith(b"RIFF") and content[8:12] == b"WEBP"
    elif extension in (".tif", ".tiff"):
        valid_signature = content.startswith((b"II*\x00", b"MM\x00*"))
    elif extension == ".txt":
        try:
            decoded = content.decode("utf-8")
            valid_signature = "\x00" not in decoded
        except UnicodeDecodeError:
            valid_signature = False

    if not valid_signature:
        raise FileStorageError("The uploaded content is invalid or does not match the selected file type.")
    return safe_name[:255], detected_type


def save_document(user_id: int, family_member_id: int, filename: str, content: bytes) -> str:
    """Persist a document and return a relative opaque storage key."""
    root = settings.storage_path
    folder = root / "documents" / str(user_id) / str(family_member_id)
    folder.mkdir(parents=True, exist_ok=True)
    extension = Path(filename).suffix.lower()
    storage_name = f"{uuid.uuid4().hex}{extension}.enc" if settings.STORAGE_ENCRYPTION_ENABLED else f"{uuid.uuid4().hex}{extension}"
    target = folder / storage_name
    data = _cipher().encrypt(content) if settings.STORAGE_ENCRYPTION_ENABLED else content
    try:
        with target.open("xb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
    except OSError as exc:
        raise FileStorageError("Unable to store the uploaded file.") from exc
    return target.relative_to(root).as_posix()


def read_document(storage_key: str) -> bytes:
    root = settings.storage_path.resolve()
    target = (root / storage_key).resolve()
    if root not in target.parents or not target.is_file():
        raise FileStorageError("Stored document was not found.")
    try:
        data = target.read_bytes()
        return _cipher().decrypt(data) if settings.STORAGE_ENCRYPTION_ENABLED else data
    except (OSError, InvalidToken) as exc:
        raise FileStorageError("Stored document could not be read or decrypted.") from exc


def delete_document(storage_key: str) -> None:
    root = settings.storage_path.resolve()
    target = (root / storage_key).resolve()
    if root in target.parents and target.is_file():
        target.unlink(missing_ok=True)
