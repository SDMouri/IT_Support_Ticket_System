# Local Deployment Guide

## Backend

1. Configure a private `.env`.
2. Set a strong `JWT_SECRET` and approved CORS origins.
3. Preserve `data/it_support.db` and keep `PRAGMA foreign_keys = ON`.
4. Start Uvicorn on localhost or a private network interface.

## Frontend

1. Set `VITE_API_URL` for the deployed backend origin.
2. Run `npm.cmd run build`.
3. Serve `frontend/dist/` with a local static server.

The SQLite database and Ollama server remain local components. Do not expose the backend or database publicly without a production security review.
