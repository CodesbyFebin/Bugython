#!/usr/bin/env python3
"""Build and verify a pinned, explicit SQLite 3.54.1 source backport.

The existing Alpine package identity and scanner findings remain visible.
No scanner suppression, version relabeling, or production approval is implied.
"""
import argparse
import hashlib
import json
import os
import re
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
# Exact upstream test additions, independent of unrelated trunk context.
REGRESSIONS = (
    ("CVE-2026-154740", "fts5corruptD.test", "rc38-corruptD.test",
     "298c512cca306fb8c6b269f8a6a3f6413902be3a6b0677d62dbf13f42df85051", True),
    ("CVE-2026-154740", "fts5secure.test", "rc38-secure.test",
     "44632e10d503751c6ced9f7a753941faec8c5febe941de65454edf8996b5c8d3", False),
    ("CVE-2026-154739", "fts5misc.test", "rc38-misc.test",
     "aa9382db072c7d0e4d59ef728ae1b78abf65ac6a259a6c19c0a24aa11d78986c", False),
)
REGRESSION_COUNTS = {"rc38-corruptD.test": 4, "rc38-secure.test": 10, "rc38-misc.test": 170}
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


def regression_additions(patch, name, expected):
    path = ("ext/fts5/test/" + name).encode()
    marker = b"diff --git a/" + path + b" b/" + path + b"\n"
    if patch.count(marker) != 1:
        raise ValueError("missing or ambiguous upstream regression diff")
    section = patch.split(marker)[1].split(b"\ndiff --git ")[0]
    lines = section.splitlines(keepends=True)
    if any(line.startswith(b"-") and not line.startswith(b"---") for line in lines):
        raise ValueError("regression block is not add-only")
    body = b"".join(line[1:] for line in lines if line.startswith(b"+") and not line.startswith(b"+++"))
    if sha(body) != expected:
        raise ValueError("upstream regression block digest mismatch")
    return body


def prepare_regressions(source, work):
    for cve, original, filename, expected, standalone in REGRESSIONS:
        body = regression_additions((work / (cve + ".patch")).read_bytes(), original, expected)
        if not standalone:
            # The additions are self-contained reset_db scenarios. Use fresh
            # test files rather than silently changing older expected results.
            prefix = (b"source [file join [file dirname [info script]] fts5_common.tcl]\n"
                      b"ifcapable !fts5 { error {FTS5 required} }\n"
                      b"set testprefix " + filename.encode() + b"\n")
            body = prefix + body + b"\nfinish_test\n"
        (source / "ext/fts5/test" / filename).write_bytes(body)


def run_regressions(source, log_path):
    results = []
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("wb") as log:
        for cve, original, filename, expected, _ in REGRESSIONS:
            script = source / "ext/fts5/test" / filename
            proc = subprocess.run([str((source / "testfixture").resolve()), str(script.resolve())],
                                  cwd=source, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  timeout=180, check=False)
            log.write(f"=== {cve} {filename} ===\n".encode() + proc.stdout + b"\n")
            log.flush()
            match = re.findall(rb"(\d+) errors out of (\d+) tests", proc.stdout)
            if proc.returncode or len(match) != 1 or int(match[0][0]) != 0 or int(match[0][1]) != REGRESSION_COUNTS[filename]:
                raise RuntimeError("upstream regression failed or did not execute: " + filename)
            results.append({"cve": cve, "upstream_test": original, "test": filename,
                            "upstream_additions_sha256": expected, "executed": int(match[0][1]),
                            "errors": 0})
    return results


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
        # Apply all upstream production C and header changes; separate exact
        # regression additions from unrelated newer-trunk context.
        cmd = ["git", "apply", "--include=ext/fts5/*.c", "--include=ext/fts5/*.h"]
        subprocess.run([*cmd, "--check", str(path)], cwd=source, check=True)
        subprocess.run([*cmd, str(path)], cwd=source, check=True)
    for name, digest in POST_PATCH.items():
        if sha((source / "ext/fts5" / name).read_bytes()) != digest:
            raise ValueError("backport source mismatch: " + name)
    prepare_regressions(source, work)
    return source


def verify(library, receipt):
    meta = json.loads(receipt.read_text())
    if sqlite3.sqlite_version != VERSION or meta["library_sha256"] != sha(library.read_bytes()):
        raise ValueError("SQLite version or installed binary mismatch")
    if meta.get("schema") != "bugython.sqlite-backport.v2":
        raise ValueError("missing regression-qualified backport receipt")
    regressions = meta.get("regression_tests")
    expected = {(cve, filename, digest) for cve, _, filename, digest, _ in REGRESSIONS}
    if (not isinstance(regressions, list) or len(regressions) != len(expected)
        or {(r["cve"], r["test"], r["upstream_additions_sha256"]) for r in regressions} != expected
        or any(r.get("errors") != 0 or type(r.get("executed")) is not int or r["executed"] != REGRESSION_COUNTS[r["test"]] for r in regressions)
        or sha(receipt.with_name("sqlite-backport-regression.log").read_bytes()) != meta.get("regression_log_sha256")):
        raise ValueError("missing or inconsistent upstream regression proof")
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
            "required_compile_options": sorted(REQUIRED), "regression_tests": regressions, "independent_review": False}


def build(destination, receipt):
    if sqlite3.sqlite_version != VERSION:
        raise ValueError("unexpected base SQLite version")
    with tempfile.TemporaryDirectory(prefix="sqlite-backport-") as td:
        src = prepare(Path(td))
        subprocess.run(["./configure", "--fts3", "--fts4", "--fts5", "--session",
                        "--soname=legacy", "--disable-readline"], cwd=src,
                       env={**os.environ, "CFLAGS": FLAGS}, check=True)
        subprocess.run(["make", "-j2", "libsqlite3.so", "testfixture"], cwd=src, check=True)
        log_path = receipt.with_name("sqlite-backport-regression.log")
        regressions = run_regressions(src, log_path)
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
            "schema": "bugython.sqlite-backport.v2", "base_version": VERSION,
            "source_url": SOURCE[0], "source_sha256": SOURCE[1],
            "upstream_fixes": [{"cve": c, "commit": s, "patch_sha256": h} for c, s, h in PATCHES],
            "patched_source_sha256": POST_PATCH, "original_library_sha256": original_sha,
            "library_sha256": sha(target.read_bytes()), "library": str(target),
            "package_metadata": "Alpine sqlite-libs 3.54.1-r1 retained; shared object locally rebuilt",
            "scanner_policy": "unchanged; no CVE exception; not release approval",
            "regression_scope": "three exact upstream regression additions, testfixture built from same patched source; not full upstream test suite",
            "regression_tests": regressions, "regression_log_sha256": sha(log_path.read_bytes())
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
