# Entity-Relationship Diagram — Employee IT Support Ticket Management System

| Metadata | Details |
| :--- | :--- |
| **Document ID** | `DOC-DB-002` |
| **Version** | `1.0` |
| **Status** | Draft — Pending Stakeholder Review & Approval |
| **Project Phase** | Phase 5: Database Design *(14-Phase Roadmap)* |
| **Companion Docs** | [`DATABASE_DESIGN.md`](DATABASE_DESIGN.md), [`SQL_SCHEMA.md`](SQL_SCHEMA.md) |
| **Date** | `2026-12-23` |

---

## 1. Entity-Relationship Diagram (Mermaid)

```mermaid
erDiagram
    USERS ||--o{ TICKETS : "creates (created_by)"
    USERS ||--o{ TICKETS : "assigned to (assigned_to)"
    CATEGORIES ||--o{ TICKETS : "classifies (category_id)"
    TICKETS ||--o{ COMMENTS : "has (ticket_id)"
    USERS ||--o{ COMMENTS : "authors (author_id)"
    TICKETS ||--o{ TICKET_HISTORY : "audits (ticket_id)"
    USERS ||--o{ TICKET_HISTORY : "performs (changed_by)"

    SCHEMA_MIGRATIONS {
        TEXT version PK
        TEXT applied_at
    }

    USERS {
        INTEGER id PK
        TEXT username UK
        TEXT role "Employee | IT Support Agent | Admin"
        TEXT password_hash
        TEXT password_salt
        INTEGER is_active "0 or 1"
        TEXT created_at
        TEXT updated_at
    }

    CATEGORIES {
        INTEGER id PK
        TEXT name UK "6 default seeds + Admin-managed"
        INTEGER is_active "0 or 1"
        TEXT created_at
        TEXT updated_at
    }

    TICKETS {
        INTEGER id PK
        TEXT ticket_key UK "TKT-0001..."
        TEXT title "5-150 chars"
        TEXT description "10-5000 chars"
        INTEGER category_id FK
        TEXT priority "Low | Medium | High | Critical"
        TEXT status "7 approved statuses"
        INTEGER created_by FK
        INTEGER assigned_to FK "NULL allowed"
        TEXT resolution_note "NULL unless Resolved"
        TEXT created_at
        TEXT updated_at
        TEXT resolved_at "NULL"
        TEXT closed_at "NULL"
    }

    COMMENTS {
        INTEGER id PK
        INTEGER ticket_id FK
        INTEGER author_id FK
        TEXT body "1-3000 chars"
        INTEGER is_internal "0=Public, 1=IT-only"
        TEXT created_at
    }

    TICKET_HISTORY {
        INTEGER id PK
        INTEGER ticket_id FK
        INTEGER changed_by FK
        TEXT field_name
        TEXT old_value "NULL"
        TEXT new_value "NULL"
        TEXT changed_at
    }
```

---

## 2. Relationship Summary

| Parent Entity | Child Entity | Cardinality | Foreign Key & Delete Rule |
| :--- | :--- | :---: | :--- |
| `users` | `tickets` (creator) | `1 : N` | `tickets.created_by → users.id` (`ON DELETE RESTRICT`) |
| `users` | `tickets` (assignee) | `0..1 : N` | `tickets.assigned_to → users.id` (`ON DELETE RESTRICT`, nullable) |
| `categories` | `tickets` | `1 : N` | `tickets.category_id → categories.id` (`ON DELETE RESTRICT`) |
| `tickets` | `comments` | `1 : N` | `comments.ticket_id → tickets.id` (`ON DELETE RESTRICT`) |
| `users` | `comments` | `1 : N` | `comments.author_id → users.id` (`ON DELETE RESTRICT`) |
| `tickets` | `ticket_history` | `1 : N` | `ticket_history.ticket_id → tickets.id` (`ON DELETE RESTRICT`) |
| `users` | `ticket_history` | `1 : N` | `ticket_history.changed_by → users.id` (`ON DELETE RESTRICT`) |

*(All `ON DELETE RESTRICT` rules enforce soft deactivation via `is_active = 0` so audit history and tickets are never orphaned.)*
