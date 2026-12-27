FROM node:24-alpine@sha256:deb5d6677935319519001805859a80efb24b45a7e9e291f574809f3b938eba6f AS web
WORKDIR /web
COPY apps/web/package.json apps/web/package-lock.json ./
RUN npm ci
COPY apps/web/ ./
RUN npm run build

FROM python:3.12-alpine@sha256:3ed2b2d6f92e4b4fce1ae0ea0e6759f05799626387ec288962e947565ab7d3dc
WORKDIR /app
# AgentGit executes real Git plumbing against tenant-owned bare repositories.
RUN apk add --no-cache git ca-certificates
COPY requirements.txt ./
RUN pip install --no-cache-dir --only-binary=:all: -r requirements.txt
COPY apps/api ./apps/api
COPY database/migrations ./database/migrations
COPY fixtures ./fixtures
COPY integrations/hackasandbox ./integrations/hackasandbox
COPY scripts/git_storage_backup.py scripts/kaggle_kernel.sh ./scripts/
COPY --from=web /web/dist ./apps/web/dist
ENV HOST=0.0.0.0 BUGYTHON_DB=/data/bb.db
RUN mkdir -p /data
CMD ["python", "apps/api/server.py"]
