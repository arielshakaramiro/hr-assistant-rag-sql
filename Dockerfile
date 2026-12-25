# One image: build the frontend, then serve it from the FastAPI backend (ADR-10).
# Stage 1 — build the React/Vite static bundle.
FROM node:22-slim AS frontend
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# Stage 2 — the Python backend, with the built frontend copied in.
FROM python:3.12-slim AS app
WORKDIR /app

# System deps kept minimal; psycopg uses the binary wheel.
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    PIP_DEFAULT_TIMEOUT=180 PIP_RETRIES=5

COPY backend/ ./backend/
# Embeddings are called over HTTP (no in-process model), so there is no torch/sentence-transformers
# to install — the image stays small and fits a 512 MB host.
RUN pip install ./backend
COPY data/policy ./data/policy
COPY --from=frontend /frontend/dist ./frontend/dist

WORKDIR /app/backend
EXPOSE 8000

# Run migrations, ingest the handbook if there are no chunks yet (a failure there is logged
# and the server still starts), then the server. The DB URL and LLM settings come from the environment.
CMD ["sh", "-c", "alembic upgrade head && { python -m app.db.seed --policies-if-empty || echo 'handbook ingestion failed'; } && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
