"""Password hashes and non-recoverable opaque account-token digests."""

from __future__ import annotations

import hashlib
import secrets

from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError


_password_hasher = PasswordHasher(type=Type.ID)


def hash_password(password: str) -> str:
    if not 10 <= len(password) <= 128:
        raise ValueError("Password must contain 10 to 128 characters")
    return _password_hasher.hash(password)


def verify_password(hash_value: str, password: str) -> bool:
    if not 10 <= len(password) <= 128 or not hash_value.startswith("$argon2id$"):
        return False
    try:
        return _password_hasher.verify(hash_value, password)
    except (InvalidHashError, VerificationError):
        return False


def hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def new_opaque_token() -> tuple[str, str]:
    raw = secrets.token_urlsafe(32)
    return raw, hash_token(raw)
