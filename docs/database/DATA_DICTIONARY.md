# Data Dictionary

## Existing Core Tables

| Table | Key Columns | Notes |
| :--- | :--- | :--- |
| `users` | `id`, `username`, `role`, `password_hash`, `password_salt`, `is_active` | Password values are never exposed by DTOs or API responses. |
| `categories` | `id`, `name`, `is_active` | Historical tickets retain category references. |
| `tickets` | `id`, `ticket_key`, `title`, `description`, `category_id`, `priority`, `status`, `created_by`, `assigned_to` | 7 approved statuses and 4 priorities. |
| `comments` | `id`, `ticket_id`, `author_id`, `body`, `is_internal`, `created_at` | Internal notes are hidden from Employees. |
| `ticket_history` | `id`, `ticket_id`, `changed_by`, `field_name`, `old_value`, `new_value`, `changed_at` | Append-only audit trail. |
| `login_lockouts` | `username`, `failed_attempts`, `locked_until`, `updated_at` | Repeated login protection. |
| `ai_suggestions` | `id`, `ticket_id`, `requested_by`, `capability`, `model_name`, `status`, `created_at` | Metadata only; raw prompts and generated text are not stored. |

The React migration introduces no new database table and makes no destructive schema changes.
