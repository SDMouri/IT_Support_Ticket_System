"""Authentication request and active caller context schemas."""

from __future__ import annotations

import re

from pydantic import BaseModel, ConfigDict, Field, field_validator

from schemas.enums import Role

USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{2,31}$")


def normalize_and_validate_username(value: str) -> str:
    """Trim, validate (3-32 chars, ^[A-Za-z0-9._-]+$ starting with letter/digit), and lowercase."""
    cleaned = value.strip()
    if not (3 <= len(cleaned) <= 32) or not USERNAME_PATTERN.match(cleaned):
        raise ValueError(
            "Username must be 3-32 characters, start with a letter or digit, "
            "and contain only letters, digits, '.', '_', or '-'."
        )
    return cleaned.lower()


class LoginRequest(BaseModel):
    """Validated login credentials submitted by a user (DEC-011)."""

    model_config = ConfigDict(str_strip_whitespace=True)

    username: str = Field(..., min_length=1)
    password: str = Field(..., min_length=1)

    @field_validator("username")
    @classmethod
    def _normalize_username(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if not cleaned:
            raise ValueError("Username must not be blank.")
        return cleaned

    @field_validator("password")
    @classmethod
    def _reject_blank_password(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Password must not be blank.")
        return value


class ActorContext(BaseModel):
    """Authenticated caller identity passed to service methods (never contains hashes)."""

    model_config = ConfigDict(frozen=True)

    id: int = Field(..., gt=0)
    username: str = Field(..., min_length=1)
    role: Role
    is_active: bool = True
