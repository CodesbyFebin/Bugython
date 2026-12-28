"""Disposable, bounded PostgreSQL 16 fixture using the pinned pgserver wheel.

Only loopback TCP, a random SCRAM credential and a new private data directory
are used. No external database URL is accepted. Production connections are
unaffected. Optional legacy BB_PGDATA remains available to explicit callers.
"""
import atexit
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import tempfile
from urllib.parse import quote, urlencode

import pgserver
import psycopg


def start():
    explicit = os.environ.get("BB_PGDATA")
    if explicit:
        # Preserve the existing operator-selected test directory behavior.
        return pgserver.get_server(explicit).get_uri()

    directory = Path(tempfile.mkdtemp(prefix="bugython-pg16-"))
    data = directory / "data"
    binaries = Path(pgserver.__file__).resolve().parent / "pginstall" / "bin"
    password_file = directory / "password"
    password = secrets.token_hex(24)
    password_file.write_text(password + "\n")
    password_file.chmod(0o600)
    log = directory / "postgres.log"

    def cleanup():
        if (data / "postmaster.pid").exists():
            status = subprocess.run([str(binaries/"pg_ctl"), "-D", str(data), "status"],
                                    capture_output=True, timeout=10)
            if status.returncode == 0:
                stopped = subprocess.run([str(binaries/"pg_ctl"), "-D", str(data),
                                          "-m", "fast", "-w", "-t", "20", "stop"],
                                         capture_output=True, timeout=25)
                if stopped.returncode:
                    subprocess.run([str(binaries/"pg_ctl"), "-D", str(data),
                                    "-m", "immediate", "-w", "-t", "10", "stop"],
                                   check=True, capture_output=True, timeout=15)
            elif status.returncode != 3:
                raise RuntimeError("Unable to establish disposable cluster stopped")
        shutil.rmtree(directory)

    atexit.register(cleanup)
    subprocess.run([str(binaries/"initdb"), "-D", str(data), "-U", "rc38fixture",
                    "--auth=scram-sha-256", "--pwfile", str(password_file),
                    "--no-locale", "-E", "UTF8"], check=True, capture_output=True, timeout=60)
    password_file.unlink()
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    # Readiness is bounded and a port collision fails rather than connecting to
    # some other service. The data directory and login are newly generated.
    subprocess.run([str(binaries/"pg_ctl"), "-D", str(data), "-l", str(log),
                    "-o", f"-c listen_addresses=127.0.0.1 -c unix_socket_directories='' -p {port}",
                    "-w", "-t", "30", "start"], check=True, capture_output=True, timeout=40)
    options = urlencode({"connect_timeout": "5", "options": "-c lock_timeout=15000 -c statement_timeout=120000"}, quote_via=quote)
    url = f"postgresql://rc38fixture:{password}@127.0.0.1:{port}/postgres?{options}"
    with psycopg.connect(url) as conn:
        number = int(conn.execute("SHOW server_version_num").fetchone()[0])
        if not 160000 <= number < 170000:
            raise RuntimeError("PostgreSQL 16 fixture required")
        if conn.execute("SELECT current_user").fetchone()[0] != "rc38fixture":
            raise RuntimeError("Disposable PostgreSQL identity mismatch")
    print("Disposable PostgreSQL version:", number, flush=True)
    return url
