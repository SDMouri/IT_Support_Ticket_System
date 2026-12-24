"""User management schemas (never expose password hashes or salts)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

from schemas.auth import normalize_and_validate_username
from schemas.enums import Role


class UserCreate(BaseModel):
    """Admin-submitted payload to create a new user account (DEC-011)."""

    username: str = Field(..., min_length=1)
    role: Role
    password: str = Field(..., min_length=15, max_length=128)

    @field_validator("username")
    @classmethod
    def _validate_username(cls, value: str) -> str:
        return normalize_and_validate_username(value)

    @field_validator("password")
    @classmethod
    def _validate_password(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Password must not be blank.")
        if not (15 <= len(value) <= 128):
            raise ValueError("Password must be between 15 and 128 characters.")
        return value


class UserRoleUpdate(BaseModel):
    """Admin-submitted payload to update a user's role."""

    role: Role


class UserActiveUpdate(BaseModel):
    """Admin-submitted payload to activate or deactivate a user."""

    is_active: bool


class UserPublicDTO(BaseModel):
    """Safe user display DTO excluding password_hash and password_salt."""

    model_config = ConfigDict(frozen=True)

    id: int
    username: str
    role: Role
    is_active: bool
    created_at: str
    updated_at: str
