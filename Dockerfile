FROM node:24-alpine@sha256:deb5d6677935319519001805859a80efb24b45a7e9e291f574809f3b938eba6f AS web
# Exact corrected APK versions present in Alpine v3.25 main for both supported architectures.
RUN apk add --no-cache --upgrade busybox=1.38.0-r13 busybox-binsh=1.38.0-r13 ssl_client=1.38.0-r13
# The bundled npm toolchain has high-severity findings. Do not run it.
RUN rm -rf /usr/local/lib/node_modules/npm /usr/local/bin/npm /usr/local/bin/npx /usr/local/bin/pnpm /usr/local/bin/pnpx
WORKDIR /web
COPY apps/web/package.json apps/web/package-lock.json apps/web/pnpm-lock.yaml apps/web/pnpm-workspace.yaml apps/web/image-build-tools.mjs ./
COPY docs/container-build-tools.json ./
RUN node image-build-tools.mjs --install && pnpm install --frozen-lockfile
COPY apps/web/ ./
RUN pnpm run build

FROM python:3.12-alpine@sha256:3ed2b2d6f92e4b4fce1ae0ea0e6759f05799626387ec288962e947565ab7d3dc
RUN apk add --no-cache --upgrade busybox=1.38.0-r13 busybox-binsh=1.38.0-r13 ssl_client=1.38.0-r13 krb5-libs=1.22.5-r0 sqlite-libs=3.54.1-r1
# Explicit source backport, preserving the Alpine package record and unmodified
# installed vulnerability gate. Build inputs are hash-pinned; no toolchain ships.
COPY scripts/sqlite_backport.py /usr/local/share/bugython/sqlite_backport.py
RUN apk add --no-cache --virtual .sqlite-backport-build build-base git zlib-dev tcl-dev \
    && python /usr/local/share/bugython/sqlite_backport.py build --library /usr/lib/libsqlite3.so.0 --receipt /usr/local/share/bugython/sqlite-backport.json \
    && apk del .sqlite-backport-build \
    && python /usr/local/share/bugython/sqlite_backport.py verify --library /usr/lib/libsqlite3.so.0 --receipt /usr/local/share/bugython/sqlite-backport.json
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir --only-binary=:all: -r requirements.txt
COPY apps/api ./apps/api
COPY database/migrations ./database/migrations
COPY fixtures ./fixtures
COPY integrations/hackasandbox ./integrations/hackasandbox
COPY --from=web /web/dist ./apps/web/dist
ENV HOST=0.0.0.0 BUGYTHON_DB=/data/bb.db
RUN mkdir -p /data
CMD ["python", "apps/api/server.py"]
