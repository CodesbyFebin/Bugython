FROM node:20-slim AS web
WORKDIR /web
COPY apps/web/package.json apps/web/package-lock.json ./
RUN npm ci
COPY apps/web/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY apps/api ./apps/api
COPY fixtures ./fixtures
COPY integrations/hackasandbox ./integrations/hackasandbox
COPY --from=web /web/dist ./apps/web/dist
ENV HOST=0.0.0.0 BUGYTHON_DB=/data/bb.db
RUN mkdir -p /data
CMD ["python", "apps/api/server.py"]
