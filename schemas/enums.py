"""Approved domain enums for roles, ticket priorities, and ticket statuses."""

from __future__ import annotations

from enum import Enum


class Role(str, Enum):
    """Three approved user roles (IT Managers are included under Admin)."""

    EMPLOYEE = "Employee"
    AGENT = "IT Support Agent"
    ADMIN = "Admin"


class Priority(str, Enum):
    """Four approved ticket priority levels."""

    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class TicketStatus(str, Enum):
    """Seven approved ticket statuses (DEC-005)."""

    OPEN = "Open"
    ASSIGNED = "Assigned"
    IN_PROGRESS = "In Progress"
    PENDING = "Pending"
    RESOLVED = "Resolved"
    CLOSED = "Closed"
    REOPENED = "Reopened"
