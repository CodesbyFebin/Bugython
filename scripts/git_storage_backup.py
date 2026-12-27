#!/usr/bin/env python3
"""Offline, integrity-checked backup/restore for Bugython's persistent AgentGit volume.

Run while Bugython is stopped or repository writes are otherwise quiesced:
  python3 scripts/git_storage_backup.py backup --root /data/agentgit --out /backup/agentgit.tar.gz
  python3 scripts/git_storage_backup.py verify --archive /backup/agentgit.tar.gz
  python3 scripts/git_storage_backup.py restore --archive /backup/agentgit.tar.gz --root /data/agentgit

The restore operation refuses to overwrite a non-empty destination.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import tarfile
import tempfile
import time

MANIFEST = ".bugython-git-manifest.json"
FORMAT = "bugython-agentgit-volume-v1"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def git(repo, *args):
    p = subprocess.run(["git", "--git-dir", str(repo), *args], stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, text=True, timeout=60,
                       env={**os.environ, "GIT_TERMINAL_PROMPT": "0",
                            "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull})
    if p.returncode:
        raise RuntimeError("git " + " ".join(args) + " failed: " + p.stderr[-1000:])
    return p.stdout.strip()


def inventory(root):
    root = Path(root).resolve(strict=True)
    files, repos = [], []
    for base, dirs, names in os.walk(root, followlinks=False):
        bp = Path(base)
        for d in list(dirs):
            p = bp / d
            if p.is_symlink():
                raise ValueError("symlink in Git volume: " + str(p.relative_to(root)))
        for name in names:
            p = bp / name
            rel = p.relative_to(root).as_posix()
            if p.is_symlink() or not p.is_file():
                raise ValueError("non-regular Git volume entry: " + rel)
            files.append({"path": rel, "bytes": p.stat().st_size, "sha256": sha256(p)})
        if (bp / "config").is_file() and (bp / "HEAD").is_file() and (bp / "objects").is_dir():
            repos.append(bp)
    repo_rows = []
    for repo in sorted(repos):
        git(repo, "fsck", "--full")
        refs = git(repo, "for-each-ref", "--format=%(refname) %(objectname)")
        repo_rows.append({"path": repo.relative_to(root).as_posix(), "refs": refs.splitlines()})
    files.sort(key=lambda x: x["path"])
    return root, files, repo_rows


def make_manifest(root):
    root, files, repos = inventory(root)
    return {"format": FORMAT, "created_unix": int(time.time()), "file_count": len(files),
            "repo_count": len(repos), "files": files, "repositories": repos}


def safe_name(name):
    p = PurePosixPath(name)
    return (not p.is_absolute() and "\\" not in name and "\x00" not in name
            and ":" not in name and all(x not in ("", ".", "..") for x in p.parts))


def inspect_archive(archive, target):
    with tarfile.open(archive, "r:gz") as tf:
        members = tf.getmembers()
        for m in members:
            if not safe_name(m.name) or not (m.isfile() or m.isdir()):
                raise ValueError("unsafe archive member: " + m.name)
        tf.extractall(target, members=members, filter="data")
    root = Path(target)
    manifest_path = root / MANIFEST
    if not manifest_path.is_file():
        raise ValueError("Git volume manifest missing")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("format") != FORMAT:
        raise ValueError("unsupported Git volume backup format")
    expected = {x["path"]: x for x in manifest.get("files", [])}
    actual = {}
    for p in root.rglob("*"):
        if p.is_symlink():
            raise ValueError("symlink found in restored archive")
        if p.is_file() and p.name != MANIFEST:
            rel = p.relative_to(root).as_posix()
            actual[rel] = p
    if set(actual) != set(expected):
        raise ValueError("archive file inventory does not match manifest")
    for rel, p in actual.items():
        row = expected[rel]
        if p.stat().st_size != row["bytes"] or sha256(p) != row["sha256"]:
            raise ValueError("archive digest mismatch: " + rel)
    _, _, repos = inventory(root)
    if repos != manifest.get("repositories"):
        raise ValueError("Git repository refs do not match the recorded manifest inventory")
    return manifest, root


def backup(root, out):
    manifest = make_manifest(root)
    out = Path(out).resolve()
    if out.exists():
        raise ValueError("backup output already exists; refusing overwrite")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="bugython-git-backup-") as td:
        stage = Path(td) / "volume"
        shutil.copytree(root, stage, symlinks=False)
        (stage / MANIFEST).write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        tmp = out.with_suffix(out.suffix + ".tmp")
        with tarfile.open(tmp, "w:gz", compresslevel=6) as tf:
            for p in sorted(stage.rglob("*")):
                tf.add(p, arcname=p.relative_to(stage).as_posix(), recursive=False)
        os.replace(tmp, out)
    with tempfile.TemporaryDirectory(prefix="bugython-git-backup-verify-") as td:
        checked, _ = inspect_archive(out, td)
        if checked != manifest:
            raise ValueError("created archive does not match the source manifest")
    print(json.dumps({"archive": str(out), "sha256": sha256(out), "files": manifest["file_count"],
                      "repositories": manifest["repo_count"], "format": FORMAT}, indent=2))


def verify(archive):
    with tempfile.TemporaryDirectory(prefix="bugython-git-verify-") as td:
        manifest, _ = inspect_archive(archive, td)
        print(json.dumps({"valid": True, "files": manifest["file_count"],
                          "repositories": manifest["repo_count"], "archive_sha256": sha256(archive)}, indent=2))


def restore(archive, root):
    requested_root = Path(root)
    if requested_root.is_symlink():
        raise ValueError("restore destination must not be a symlink")
    root = requested_root.resolve()
    if root.exists() and any(root.iterdir()):
        raise ValueError("restore destination must be absent or empty; refusing overwrite")
    root.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="bugython-git-restore-") as td:
        manifest, staged = inspect_archive(archive, td)
        source = staged
        if root.exists():
            root.rmdir()
        shutil.copytree(source, root)
    (root / MANIFEST).unlink()
    print(json.dumps({"restored": str(root), "files": manifest["file_count"],
                      "repositories": manifest["repo_count"], "verified": True}, indent=2))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="command", required=True)
    b = sub.add_parser("backup"); b.add_argument("--root", required=True); b.add_argument("--out", required=True)
    v = sub.add_parser("verify"); v.add_argument("--archive", required=True)
    r = sub.add_parser("restore"); r.add_argument("--archive", required=True); r.add_argument("--root", required=True)
    a = ap.parse_args()
    if a.command == "backup": backup(a.root, a.out)
    elif a.command == "verify": verify(a.archive)
    else: restore(a.archive, a.root)


if __name__ == "__main__":
    main()
