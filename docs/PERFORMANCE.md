# Performance benchmark

Measured by `tests/perf_benchmark.py` on this machine — numbers are real, not targets.

Environment: Python 3.12.16 · Linux-6.18.0-agentenv-nestedvirt-x86_64-with-glibc2.36 · SQLite 3.40.1 · 1 CPUs · peak RSS 59.6 MB

## API latency (single client, in-process server, SQLite)

| Endpoint | n | p50 ms | p95 ms | p99 ms |
| --- | --- | --- | --- | --- |
| `GET /health` | 200 | 0.345 | 1.032 | 3.901 |
| `GET /challenges` | 100 | 1.205 | 2.008 | 2.116 |
| `GET /submissions` | 50 | 20.463 | 29.946 | 33.805 |
| `GET /leaderboard` | 100 | 0.407 | 0.494 | 0.769 |
| `GET /events` | 50 | 1.947 | 2.487 | 2.846 |
| `POST /submit` | 30 | 2.548 | 5.328 | 7.468 |
| `POST /verify` | 50 | 0.684 | 0.821 | 0.923 |

## Receipts and verification

| Operation | n | p50 ms | p95 ms | p99 ms |
| --- | --- | --- | --- | --- |
| receipt_sign | 300 | 0.075 | 0.084 | 0.103 |
| receipt_verify | 300 | 0.127 | 0.142 | 0.16 |
| verify_chain (83 events) | 30 | 13.006 | 13.797 | 16.711 |

## Throughput and concurrency

- database inserts: **487246 rows/s** (2000 rows in 0.004 s)
- concurrent clients: **702 requests/s** — 10 threads, 400 requests in 0.57 s; p50 12.633 ms, p95 32.982 ms, p99 46.814 ms
- backup: **3.91 MB/s** (0.36 MB in 0.093 s)
- restore: **0.091 s** (83 events verified)

## Browser (Chromium, headless, localhost)

- cold load of the login page: **389 ms**
- login click → dashboard ready: **788 ms**
- warm reload of the dashboard (signed in): **115 ms**

## Notes

- Single process, localhost, SQLite; no TLS and no reverse proxy in the path.
- These are a snapshot of one run on a shared sandbox CPU — rerun the script for your own numbers.
- No PostgreSQL timing is recorded here; the PostgreSQL suite (`tests/pg_suite.py`) checks correctness only.
