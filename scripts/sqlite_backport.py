#!/usr/bin/env python3
"""Build and verify a pinned, explicit SQLite 3.54.1 source backport.

The existing Alpine package identity and scanner findings remain visible.
No scanner suppression, version relabeling, or production approval is implied.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import tempfile
from urllib.request import urlopen
import zipfile

VERSION = "3.54.1"
SOURCE = ("https://www.sqlite.org/2026/sqlite-src-3540100.zip",
          "387e7f6cad4797b17848c07d453dc6606917bb356a6cfe5a3abafd38c240c71b")
PATCHES = (
    ("CVE-2026-154740", "2e21a28e8d6f579abceae3e995797a866e83356e",
     "104d79ae121b5c9736413ecf684a8fbcd7ac81f7969617983434aeb9f69cc1c0"),
    ("CVE-2026-154739", "2f98790dd224128726c92a5771334d50fbab5f3a",
     "0a0e696633ed80f934a94b218636d4f70d02eb590c64a2601f0621007e4aa126"),
)
POST_PATCH = {
    "fts5Int.h": "6fa163273855ec322cec78c4664d0a7cdc4ba130508ca9adeb30d0cd61feb58d",
    "fts5_buffer.c": "9179e2f6e9b2faf3466c072e9f83da0f68811a21e05fb0d503c4b617bf10eb75",
    "fts5_config.c": "bfea69d3e838bb0784ba2b379c6a9c743fbfd0a6355fb2ecd4267a32db94a0d2",
    "fts5_expr.c": "daa359f6b9e37d65f747b05b6ee3d658268b996b81c2d1aed08c89867bba06f1",
    "fts5_index.c": "e4bc633ad6b07894487c33bcbf2695bf3b6faf77466f6cb59bb4109a25c6415f",
}
FLAGS = ("-O2 -DSQLITE_ENABLE_FTS3_PARENTHESIS -DSQLITE_ENABLE_COLUMN_METADATA "
         "-DSQLITE_SECURE_DELETE -DSQLITE_ENABLE_UNLOCK_NOTIFY -DSQLITE_ENABLE_RTREE "
         "-DSQLITE_ENABLE_GEOPOLY -DSQLITE_USE_URI -DSQLITE_ENABLE_DBSTAT_VTAB "
         "-DSQLITE_SOUNDEX -DSQLITE_MAX_VARIABLE_NUMBER=250000")
REQUIRED = {"ENABLE_FTS3", "ENABLE_FTS4", "ENABLE_FTS5", "ENABLE_RTREE",
            "ENABLE_GEOPOLY", "ENABLE_SESSION", "ENABLE_COLUMN_METADATA",
            "ENABLE_UNLOCK_NOTIFY", "SECURE_DELETE", "MAX_VARIABLE_NUMBER=250000"}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(url, expected, limit):
    with urlopen(url, timeout=120) as f:
        data = f.read(limit + 1)
    if len(data) > limit or sha(data) != expected:
        raise ValueError("pinned source/patch digest or size mismatch: " + url)
    return data


def stable_context(data):
    # The upstream version uses bBadkey; this release uses *pbBadkey.
    # Only a context line changes; no added or removed source line is altered.
    old = b"       bBadkey = 1;\n"
    if data.count(old) != 1:
        raise ValueError("unexpected upstream patch context")
    return data.replace(old, b"       *pbBadkey = 1;\n")


def prepare(work):
    archive = work / "source.zip"
    archive.write_bytes(load(*SOURCE, 32 * 1024 * 1024))
    with zipfile.ZipFile(archive) as z:
        if any(Path(n).is_absolute() or ".." in Path(n).parts or
               not n.startswith("sqlite-src-3540100/") and n != "sqlite-src-3540100"
               for n in z.namelist()):
            raise ValueError("unexpected archive path")
        z.extractall(work)
        for entry in z.infolist():
            if not entry.is_dir() and (entry.external_attr >> 16) & 0o111:
                (work / entry.filename).chmod(0o755)
    source = work / "sqlite-src-3540100"
    for cve, commit, digest in PATCHES:
        patch = load(f"https://github.com/sqlite/sqlite/commit/{commit}.patch", digest, 1024 * 1024)
        if cve == "CVE-2026-154739":
            patch = stable_context(patch)
        path = work / (cve + ".patch")
        path.write_bytes(patch)
        # Apply all upstream production C and header changes. Regression tests
        # from the newer trunk differ in context and are not passed off as run.
        cmd = ["git", "apply", "--include=ext/fts5/*.c", "--include=ext/fts5/*.h"]
        subprocess.run([*cmd, "--check", str(path)], cwd=source, check=True)
        subprocess.run([*cmd, str(path)], cwd=source, check=True)
    for name, digest in POST_PATCH.items():
        if sha((source / "ext/fts5" / name).read_bytes()) != digest:
            raise ValueError("backport source mismatch: " + name)
    return source


def verify(library, receipt):
    meta = json.loads(receipt.read_text())
    if sqlite3.sqlite_version != VERSION or meta["library_sha256"] != sha(library.read_bytes()):
        raise ValueError("SQLite version or installed binary mismatch")
    maps = Path("/proc/self/maps").read_text().splitlines()
    mapped = {Path(line.split()[-1]).resolve() for line in maps
              if "libsqlite3.so" in line and line.split()[-1].startswith("/")}
    if mapped != {library.resolve()}:
        raise ValueError("Python did not load precisely the pinned backported library")
    with sqlite3.connect(":memory:") as db:
        opts = {r[0] for r in db.execute("PRAGMA compile_options")}
        if not REQUIRED <= opts:
            raise ValueError("SQLite feature regression: " + str(REQUIRED - opts))
        db.execute("CREATE VIRTUAL TABLE search USING fts5(body, prefix='2 3')")
        db.executemany("INSERT INTO search(body) VALUES (?)", [(f"alpha beta {i}",) for i in range(128)])
        if db.execute("SELECT count(*) FROM search WHERE search MATCH 'alp*'").fetchone()[0] != 128:
            raise ValueError("FTS prefix regression")
        db.execute("DELETE FROM search WHERE rowid % 2 = 0")
        db.execute("INSERT INTO search(search) VALUES ('optimize')")
        db.execute("INSERT INTO search(search) VALUES ('integrity-check')")
        if db.execute("SELECT count(*) FROM search WHERE search MATCH 'beta'").fetchone()[0] != 64:
            raise ValueError("FTS merge/delete regression")
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("SQLite integrity regression")
        source_id = db.execute("SELECT sqlite_source_id()").fetchone()[0]
    return {"loaded_library": str(library.resolve()), "sha256": meta["library_sha256"],
            "version": VERSION, "source_id": source_id, "functional_fts5": True,
            "required_compile_options": sorted(REQUIRED), "independent_review": False}


def build(destination, receipt):
    if sqlite3.sqlite_version != VERSION:
        raise ValueError("unexpected base SQLite version")
    with tempfile.TemporaryDirectory(prefix="sqlite-backport-") as td:
        src = prepare(Path(td))
        subprocess.run(["./configure", "--fts3", "--fts4", "--fts5", "--session",
                        "--soname=legacy", "--disable-readline"], cwd=src,
                       env={**os.environ, "CFLAGS": FLAGS}, check=True)
        subprocess.run(["make", "-j2", "libsqlite3.so"], cwd=src, check=True)
        built = src / "libsqlite3.so"
        # Replace the real shared object rather than adding a second vulnerable
        # library. Preserve the APK identity and disclose the byte override.
        target = destination.resolve()
        if not target.is_file():
            raise ValueError("expected existing shared library")
        original_sha = sha(target.read_bytes())
        shutil.copyfile(built, target.with_name(target.name + ".rc38-tmp"))
        target.with_name(target.name + ".rc38-tmp").chmod(0o755)
        os.replace(target.with_name(target.name + ".rc38-tmp"), target)
        receipt.parent.mkdir(parents=True, exist_ok=True)
        receipt.write_text(json.dumps({
            "schema": "bugython.sqlite-backport.v1", "base_version": VERSION,
            "source_url": SOURCE[0], "source_sha256": SOURCE[1],
            "upstream_fixes": [{"cve": c, "commit": s, "patch_sha256": h} for c, s, h in PATCHES],
            "patched_source_sha256": POST_PATCH, "original_library_sha256": original_sha,
            "library_sha256": sha(target.read_bytes()), "library": str(target),
            "package_metadata": "Alpine sqlite-libs 3.54.1-r1 retained; shared object locally rebuilt",
            "scanner_policy": "unchanged; no CVE exception; not release approval",
            "regression_scope": "newer upstream regression test patches not applied; functional smoke only"
        }, indent=2, sort_keys=True) + "\n")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["build", "verify"])
    p.add_argument("--library", type=Path, required=True)
    p.add_argument("--receipt", type=Path, required=True)
    a = p.parse_args()
    if a.action == "build":
        build(a.library, a.receipt)
    else:
        print(json.dumps(verify(a.library, a.receipt), sort_keys=True))


if __name__ == "__main__":
    main()
