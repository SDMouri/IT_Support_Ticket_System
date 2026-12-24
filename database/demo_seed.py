
"""Idempotent demo-data seeder for the IT Support Ticket System."""

from __future__ import annotations

import sqlite3
from datetime import datetime

from config.settings import get_settings
from database.connection import get_connection, transaction


DEMO_TICKETS = [
    ("TKT-DEMO-001", "Laptop not starting", "Laptop does not power on after pressing the power button. The user needs help restoring access to their workstation.", "Hardware", "Critical", "In Progress", "Employee", "2026-12-01"),
    ("TKT-DEMO-002", "Office Wi-Fi connection issue", "Unable to connect to the office Wi-Fi network. Other devices appear to be working normally.", "Network", "High", "Pending", "Employee", "2026-12-02"),
    ("TKT-DEMO-003", "Outlook application crashing", "Microsoft Outlook closes unexpectedly when the user opens an email attachment.", "Email", "High", "Resolved", "Employee", "2026-12-03"),
    ("TKT-DEMO-004", "Repository access required", "The employee needs read access to the internal source-code repository for a new project.", "Access Management", "Medium", "Open", "Employee", "2026-12-04"),
    ("TKT-DEMO-005", "Python installation request", "Python development tools are required on the employee workstation for an assigned development task.", "Software", "Medium", "Assigned", "Employee", "2026-12-05"),
    ("TKT-DEMO-006", "Keyboard keys not responding", "Several keys on the external keyboard are intermittently not responding.", "Hardware", "Low", "Closed", "Employee", "2026-12-06"),
    ("TKT-DEMO-007", "VPN connection failure", "The employee cannot establish a VPN connection while working remotely.", "Network", "High", "In Progress", "Employee", "2026-12-07"),
    ("TKT-DEMO-008", "Password reset assistance", "The employee needs assistance resetting their corporate account password.", "Access Management", "Medium", "Resolved", "Employee", "2026-12-08"),
    ("TKT-DEMO-009", "Teams microphone not working", "The microphone is not detected during Microsoft Teams meetings.", "Software", "Medium", "Pending", "Employee", "2026-12-09"),
    ("TKT-DEMO-010", "Printer not responding", "The department printer is not responding to print requests from the employee workstation.", "Hardware", "Low", "Closed", "Employee", "2026-12-10"),
    ("TKT-DEMO-011", "Shared mailbox access", "The employee requires access to the department shared mailbox.", "Email", "Medium", "Open", "Employee", "2026-12-11"),
    ("TKT-DEMO-012", "System running slowly", "The workstation has become unusually slow when opening applications and switching between tasks.", "Other", "High", "Reopened", "Employee", "2026-12-12"),
    ("TKT-DEMO-013", "Network drive unavailable", "The employee cannot access the shared department network drive.", "Network", "High", "In Progress", "Employee", "2026-12-13"),
    ("TKT-DEMO-014", "Software license activation", "The installed development application reports that its license is not activated.", "Software", "Medium", "Resolved", "Employee", "2026-12-14"),
    ("TKT-DEMO-015", "New employee account setup", "A new employee requires access to the standard company applications and systems.", "Access Management", "Medium", "Open", "Employee", "2026-12-15"),
]

# One public comment per ticket.
PUBLIC_COMMENTS = [
    ("TKT-DEMO-001", "Employee", "The laptop still does not start. Please investigate as soon as possible."),
    ("TKT-DEMO-002", "Employee", "I have restarted the laptop, but the Wi-Fi issue continues."),
    ("TKT-DEMO-003", "IT Support Agent", "Outlook profile was repaired and the attachment issue was tested successfully."),
    ("TKT-DEMO-004", "Employee", "Please provide access when the required approval is available."),
    ("TKT-DEMO-005", "IT Support Agent", "The installation request is being reviewed."),
    ("TKT-DEMO-006", "IT Support Agent", "The faulty keyboard was replaced and tested."),
    ("TKT-DEMO-007", "Employee", "The VPN connection still fails after restarting the client."),
    ("TKT-DEMO-008", "IT Support Agent", "Password reset instructions were provided to the employee."),
    ("TKT-DEMO-009", "Employee", "The microphone is still not detected in meetings."),
    ("TKT-DEMO-010", "IT Support Agent", "The printer connection was restored and a test page printed."),
    ("TKT-DEMO-011", "Employee", "Please let me know when shared mailbox access is available."),
    ("TKT-DEMO-012", "Employee", "The performance issue has returned after the previous troubleshooting."),
    ("TKT-DEMO-013", "IT Support Agent", "Network drive connectivity is being investigated."),
    ("TKT-DEMO-014", "IT Support Agent", "License activation was completed and verified."),
    ("TKT-DEMO-015", "Employee", "Please include the standard development tools in the setup."),
]

# Private internal notes. Only support agents/admins author these.
INTERNAL_COMMENTS = [
    ("TKT-DEMO-001", "IT Support Agent", "Internal: Hardware diagnostics are required. Check power adapter and device warranty.", 1),
    ("TKT-DEMO-002", "IT Support Agent", "Internal: Check wireless authentication logs and access-point connectivity.", 1),
    ("TKT-DEMO-003", "IT Support Agent", "Internal: Profile repair completed. No further issue observed.", 1),
    ("TKT-DEMO-005", "IT Support Agent", "Internal: Verify approved software package and installation permissions.", 1),
    ("TKT-DEMO-007", "IT Support Agent", "Internal: Review VPN authentication and gateway logs.", 1),
    ("TKT-DEMO-009", "IT Support Agent", "Internal: Check microphone permissions and device driver.", 1),
    ("TKT-DEMO-012", "Admin", "Internal: Compare resource utilization and endpoint health reports.", 1),
    ("TKT-DEMO-013", "IT Support Agent", "Internal: Investigate file server availability and network path.", 1),
    ("TKT-DEMO-014", "IT Support Agent", "Internal: License activation confirmed against the assigned entitlement.", 1),
    ("TKT-DEMO-015", "Admin", "Internal: Confirm the approved access profile before provisioning.", 1),
]

AI_EVENTS = [
    ("TKT-DEMO-001", "classification", "generated"),
    ("TKT-DEMO-001", "classification", "accepted"),
    ("TKT-DEMO-002", "priority", "generated"),
    ("TKT-DEMO-003", "summary", "generated"),
    ("TKT-DEMO-003", "summary", "accepted"),
    ("TKT-DEMO-007", "reply_draft", "generated"),
    ("TKT-DEMO-007", "reply_draft", "rejected"),
    ("TKT-DEMO-009", "classification", "generated"),
    ("TKT-DEMO-012", "priority", "unavailable"),
    ("TKT-DEMO-013", "summary", "validation_failed"),
]


def timestamp(day: str, hour: int = 10) -> str:
    return f"{day} {hour:02d}:00:00"


def find_role_user(conn: sqlite3.Connection, role: str) -> sqlite3.Row:
    """Return the first active account for a role."""
    user = conn.execute(
        """
        SELECT id, username, role
        FROM users
        WHERE role = ? AND is_active = 1
        ORDER BY id
        LIMIT 1
        """,
        (role,),
    ).fetchone()

    if user is None:
        raise RuntimeError(
            f"No active user found for role '{role}'. "
            "Run the existing starter-account seeder first."
        )

    return user


def find_categories(conn: sqlite3.Connection) -> dict[str, int]:
    rows = conn.execute(
        "SELECT id, name FROM categories WHERE is_active = 1"
    ).fetchall()

    category_map = {row["name"].strip().casefold(): row["id"] for row in rows}

    required = {
        "Hardware",
        "Software",
        "Network",
        "Access Management",
        "Email",
        "Other",
    }

    missing = [name for name in required if name.casefold() not in category_map]

    if missing:
        raise RuntimeError(
            "Missing active categories: " + ", ".join(sorted(missing))
        )

    return category_map


def insert_if_missing(
    conn: sqlite3.Connection,
    table: str,
    columns: tuple[str, ...],
    values: tuple,
) -> bool:
    """Insert a row only when an identical logical row does not exist."""
    where_clause = " AND ".join(f"{column} IS ?" for column in columns)
    params = tuple(values)

    existing = conn.execute(
        f"SELECT 1 FROM {table} WHERE {where_clause} LIMIT 1",
        params,
    ).fetchone()

    if existing:
        return False

    placeholders = ", ".join("?" for _ in columns)
    column_names = ", ".join(columns)

    conn.execute(
        f"INSERT INTO {table} ({column_names}) VALUES ({placeholders})",
        params,
    )
    return True


def seed_demo_data() -> None:
    settings = get_settings()
    conn = get_connection(settings.db_path)

    try:
        with transaction(conn):
            employee = find_role_user(conn, "Employee")
            agent = find_role_user(conn, "IT Support Agent")
            admin = find_role_user(conn, "Admin")
            categories = find_categories(conn)

            users = {
                "Employee": employee,
                "IT Support Agent": agent,
                "Admin": admin,
            }

            ticket_ids: dict[str, int] = {}
            ticket_count = 0

            # 1. Insert demo tickets.
            for (
                ticket_key,
                title,
                description,
                category,
                priority,
                status,
                creator_role,
                day,
            ) in DEMO_TICKETS:

                created_at = timestamp(day)
                resolved_at = (
                    timestamp(day, 15)
                    if status in {"Resolved", "Closed"}
                    else None
                )
                closed_at = (
                    timestamp(day, 16)
                    if status == "Closed"
                    else None
                )

                conn.execute(
                    """
                    INSERT OR IGNORE INTO tickets (
                        ticket_key, title, description, category_id,
                        priority, status, created_by, assigned_to,
                        resolution_note, created_at, updated_at,
                        resolved_at, closed_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        ticket_key,
                        title,
                        description,
                        categories[category.casefold()],
                        priority,
                        status,
                        users[creator_role]["id"],
                        agent["id"],
                        (
                            "Issue investigated and resolution verified."
                            if status in {"Resolved", "Closed"}
                            else None
                        ),
                        created_at,
                        timestamp(day, 16),
                        resolved_at,
                        closed_at,
                    ),
                )

                row = conn.execute(
                    "SELECT id FROM tickets WHERE ticket_key = ?",
                    (ticket_key,),
                ).fetchone()

                if row is None:
                    raise RuntimeError(f"Could not retrieve {ticket_key}")

                ticket_ids[ticket_key] = row["id"]

                if conn.execute("SELECT changes()").fetchone()[0]:
                    ticket_count += 1

            # 2. Insert public comments.
            comment_count = 0

            for ticket_key, author_role, body in PUBLIC_COMMENTS:
                ticket_id = ticket_ids[ticket_key]
                day = next(
                    item[7] for item in DEMO_TICKETS if item[0] == ticket_key
                )

                inserted = insert_if_missing(
                    conn,
                    "comments",
                    ("ticket_id", "author_id", "body", "is_internal", "created_at"),
                    (
                        ticket_id,
                        users[author_role]["id"],
                        body,
                        0,
                        timestamp(day, 11),
                    ),
                )
                comment_count += int(inserted)

            # 3. Insert private internal comments.
            for ticket_key, author_role, body, is_internal in INTERNAL_COMMENTS:
                ticket_id = ticket_ids[ticket_key]
                day = next(
                    item[7] for item in DEMO_TICKETS if item[0] == ticket_key
                )

                inserted = insert_if_missing(
                    conn,
                    "comments",
                    ("ticket_id", "author_id", "body", "is_internal", "created_at"),
                    (
                        ticket_id,
                        users[author_role]["id"],
                        body,
                        is_internal,
                        timestamp(day, 13),
                    ),
                )
                comment_count += int(inserted)

            # 4. Insert synthetic ticket history.
            history_count = 0

            for item in DEMO_TICKETS:
                ticket_key, _, _, _, priority, status, creator_role, day = item
                ticket_id = ticket_ids[ticket_key]

                history_entries = [
                    (
                        users[creator_role]["id"],
                        "created",
                        None,
                        "Ticket created",
                        timestamp(day, 10),
                    ),
                    (
                        agent["id"],
                        "priority",
                        None,
                        priority,
                        timestamp(day, 12),
                    ),
                    (
                        agent["id"],
                        "status",
                        "Open",
                        status,
                        timestamp(day, 14),
                    ),
                ]

                for changed_by, field_name, old_value, new_value, changed_at in history_entries:
                    inserted = insert_if_missing(
                        conn,
                        "ticket_history",
                        (
                            "ticket_id",
                            "changed_by",
                            "field_name",
                            "old_value",
                            "new_value",
                            "changed_at",
                        ),
                        (
                            ticket_id,
                            changed_by,
                            field_name,
                            old_value,
                            new_value,
                            changed_at,
                        ),
                    )
                    history_count += int(inserted)

            # 5. Insert AI suggestion metadata only.
            ai_count = 0

            for index, (ticket_key, capability, status) in enumerate(AI_EVENTS):
                ticket_id = ticket_ids[ticket_key]

                inserted = insert_if_missing(
                    conn,
                    "ai_suggestions",
                    (
                        "ticket_id",
                        "requested_by",
                        "capability",
                        "model_name",
                        "status",
                        "created_at",
                    ),
                    (
                        ticket_id,
                        agent["id"],
                        capability,
                        settings.ollama_model,
                        status,
                        timestamp("2026-12-20", 9 + index),
                    ),
                )
                ai_count += int(inserted)

        print("Demo data seeding completed successfully.")
        print(f"Database: {settings.db_path}")
        print(f"New tickets: {ticket_count}")
        print(f"New comments: {comment_count}")
        print(f"New history records: {history_count}")
        print(f"New AI metadata records: {ai_count}")
        print("Users and categories: reused existing records.")
        print("Login lockouts and schema migrations: unchanged.")

    finally:
        conn.close()


if __name__ == "__main__":
    seed_demo_data()
