# Security Architecture

## Authentication

- Existing usernames and salted PBKDF2-HMAC-SHA256 password hashes remain unchanged.
- FastAPI verifies credentials through `AuthService.login`.
- Successful login returns a signed JWT bearer token.
- Protected routes decode the token and re-query the active user in SQLite.

## Authorization

- All business mutations remain in existing service classes.
- Service methods verify active identity, role, and ownership.
- React route visibility is UX only and cannot replace server-side authorization.
- Existing login lockout and last-active-Admin safeguards remain enforced.

## Secrets

`JWT_SECRET` must be set to a random environment value in `.env`. Never commit `.env` or production database files.
