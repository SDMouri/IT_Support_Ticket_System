# Frontend Architecture

## Technology

- React 19
- TypeScript
- Vite
- Recharts
- Lucide React
- Vitest and React Testing Library

## Structure

`frontend/src/App.tsx` owns the authentication shell, role-aware navigation, dashboard, ticket list, and admin placeholders. API calls use bearer JWT tokens in `Authorization` headers. Protected routes are enforced by FastAPI and duplicated only as UX behavior in React.

## Security

React never contains passwords, JWT signing secrets, or database credentials. Protected server endpoints re-check actor activity and RBAC. Internal comments and AI private context are returned only through server-filtered service methods.
