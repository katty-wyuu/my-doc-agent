# Railway: one same-origin web service; Compose keeps its existing Dockerfiles.
FROM node:24-alpine AS frontend
WORKDIR /workspace
COPY package.json package-lock.json ./
COPY frontend/package.json frontend/package.json
RUN npm ci
COPY frontend frontend
RUN npm run build

FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends nginx supervisor && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY backend/pyproject.toml ./
COPY backend/app ./app
RUN pip install --no-cache-dir .
COPY backend/alembic.ini ./
COPY backend/alembic ./alembic
COPY deploy/railway ./deploy/railway
COPY --from=frontend /workspace/frontend/dist /app/static
RUN useradd --create-home paperplane
USER paperplane
RUN nginx -t -c /app/deploy/railway/nginx.conf
USER root
ENV PYTHONUNBUFFERED=1 PORT=8080 SECURE_COOKIES=true UPLOAD_DIR=/app/persistent/uploads AI_KEY_FILE=/app/persistent/ai.key
EXPOSE 8080
CMD ["python", "deploy/railway/start.py"]
