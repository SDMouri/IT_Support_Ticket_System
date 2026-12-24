"""Salted PBKDF2-HMAC-SHA256 password hashing and verification utilities."""

from __future__ import annotations

import hashlib
import hmac
import secrets

DEFAULT_PBKDF2_ITERATIONS = 600_000


def hash_password(
    password: str,
    *,
    salt: str | None = None,
    iterations: int = DEFAULT_PBKDF2_ITERATIONS,
) -> tuple[str, str]:
    """Return (password_hash_hex, salt_hex) using PBKDF2-HMAC-SHA256."""
    if not password:
        raise ValueError("Password must not be empty.")
    salt_hex = salt if salt is not None else secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt_hex.encode("utf-8"),
        iterations,
    )
    return digest.hex(), salt_hex


def verify_password(
    password: str,
    stored_hash_hex: str,
    stored_salt_hex: str,
    *,
    iterations: int = DEFAULT_PBKDF2_ITERATIONS,
) -> bool:
    """Verify a plaintext password against stored PBKDF2 hash and salt in constant time."""
    if not password or not stored_hash_hex or not stored_salt_hex:
        return False
    computed_hash_hex, _ = hash_password(
        password,
        salt=stored_salt_hex,
        iterations=iterations,
    )
    return hmac.compare_digest(computed_hash_hex, stored_hash_hex)
