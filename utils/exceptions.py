"""Typed domain exceptions for the IT Support Ticket Management System."""

from __future__ import annotations


class AppError(Exception):
    """Base exception for all application-level errors."""


class ValidationError(AppError):
    """Raised when input data violates schema or field validation rules."""


class AuthenticationError(AppError):
    """Raised when user credentials or active account checks fail."""


class AuthorizationError(AppError):
    """Raised when an authenticated actor lacks role or ownership permission."""


class NotFoundError(AppError):
    """Raised when a requested entity does not exist."""


class BusinessRuleError(AppError):
    """Raised when an operation violates domain workflow or business rules."""


class ConflictError(AppError):
    """Raised when a unique constraint or duplicate resource conflict occurs."""


class DatabaseError(AppError):
    """Raised when an unexpected SQLite persistence error occurs."""


class AIUnavailableError(AppError):
    """Raised when AI is disabled or local Ollama is unreachable/times out."""


class AIValidationError(AppError):
    """Raised when an AI response fails JSON parsing or Pydantic validation."""
