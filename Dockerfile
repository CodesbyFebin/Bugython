FROM node:24-bookworm-slim@sha256:57701ab7c5e907b8a28c043c4ae5dad66156fc2016bc05602f07d688cf2c0202 AS web
WORKDIR /web
COPY apps/web/package.json apps/web/package-lock.json ./
RUN npm ci
COPY apps/web/ ./
RUN npm run build

FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates && rm -rf /var/lib/apt/lists/*
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY apps/api ./apps/api
COPY database/migrations ./database/migrations
COPY fixtures ./fixtures
COPY integrations/hackasandbox ./integrations/hackasandbox
COPY scripts/git_storage_backup.py scripts/kaggle_kernel.sh ./scripts/
COPY --from=web /web/dist ./apps/web/dist
ENV HOST=0.0.0.0 BUGYTHON_DB=/data/bb.db
RUN mkdir -p /data
CMD ["python", "apps/api/server.py"]
