"""Common fail-closed release path policy (no file contents are inspected)."""
import re
import unicodedata

EXCLUDED_DIRS = {".git", "_.git", "node_modules", "__pycache__", ".pytest_cache", ".venv",
                 "venv", ".cache", ".wrangler", ".sites-runtime", ".mypy_cache", "git-data"}
TEMPLATES = {".env.example", ".env.template", ".env.sample"}
SENSITIVE_SUFFIXES = (".db", ".db-wal", ".db-shm", ".sqlite", ".sqlite3", ".key", ".ring",
                      ".pem", ".p12", ".pfx", ".pyc", ".pyo", ".db.tmp")


def sensitive(path):
    parts = path.split("/")
    names = [p.casefold() for p in parts]
    name = names[-1]
    return (any(p in EXCLUDED_DIRS for p in names)
            or (name.startswith(".env") and name not in TEMPLATES)
            or name.startswith(".dev.vars")
            or name.endswith(SENSITIVE_SUFFIXES))


def portable_path(path):
    if not isinstance(path, str) or not path or "\\" in path or re.search(r"[\x00-\x1f\x7f:]", path):
        return False
    for part in path.split("/"):
        if part in ("", ".", "..") or part.endswith((".", " ")):
            return False
        if part.split(".", 1)[0].upper() in {"CON", "PRN", "AUX", "NUL",
                *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}:
            return False
    return not sensitive(path)


def path_key(path):
    return unicodedata.normalize("NFC", path).casefold()
