#!/usr/bin/env python3
"""Reconstruct an archive's source Git tree from independently pinned inputs.

The product-specific generated directories are excluded from the Git tree,
not from the mandatory archive integrity check. No source is executed.
A tree match does not prove signer identity or installed-image provenance.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import stat
import tempfile
import zipfile

from runtime_bundle import MAX_TOTAL, verify

PRODUCTS = {"bugython": ("sha256", "apps/web/dist/"), "hackasandbox": ("sha1", "_site/")}


def object_digest(algorithm, kind, content):
    return hashlib.new(algorithm, kind + b" " + str(len(content)).encode("ascii") + b"\0" + content).digest()


def verify_source_tree(archive, kind, commit, archive_sha256, tree):
    algorithm, generated_prefix = PRODUCTS[kind]
    width = hashlib.new(algorithm).digest_size * 2
    if not all(isinstance(v, str) and re.fullmatch(r"[0-9a-f]{%d}" % n, v)
               for v, n in ((commit, width), (tree, width), (archive_sha256, 64))):
        raise ValueError("invalid full commit, source tree or archive pin")
    # Freeze a private snapshot so the integrity and source-tree checks read
    # the same bytes even if the caller replaces the input path.
    with tempfile.TemporaryDirectory() as tmp:
        snapshot = Path(tmp) / "archive.zip"
        remaining = MAX_TOTAL + 64 * 1024 * 1024
        with Path(archive).open("rb") as source, snapshot.open("xb") as target:
            for chunk in iter(lambda: source.read(1024 * 1024), b""):
                remaining -= len(chunk)
                if remaining < 0:
                    raise ValueError("archive exceeds input limit")
                target.write(chunk)
        return _verify_snapshot(snapshot, kind, commit, archive_sha256, tree, algorithm, generated_prefix)


def _verify_snapshot(archive, kind, commit, archive_sha256, tree, algorithm, generated_prefix):
    result = verify(Path(archive), expected=archive_sha256, commit=commit)
    if result["kind"] != kind:
        raise ValueError("archive product mismatch")
    root = {}
    file_count = 0
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            name = info.filename
            if name in ("SHA256SUMS", "RUNTIME-MANIFEST.json") or name.startswith(("runtime/", generated_prefix)):
                continue
            mode = info.external_attr >> 16
            if not stat.S_ISREG(mode) or stat.S_IMODE(mode) not in (0o644, 0o755):
                raise ValueError("unsupported source mode")
            path = [part.encode("utf-8") for part in name.split("/")]
            node = root
            for part in path[:-1]:
                child = node.setdefault(part, {})
                if not isinstance(child, dict):
                    raise ValueError("source path conflict")
                node = child
            if path[-1] in node:
                raise ValueError("duplicate or colliding source path")
            h = hashlib.new(algorithm, b"blob " + str(info.file_size).encode("ascii") + b"\0")
            with z.open(info) as f:
                for chunk in iter(lambda: f.read(1024 * 1024), b""):
                    h.update(chunk)
            node[path[-1]] = (b"100755" if mode & 0o111 else b"100644", h.digest())
            file_count += 1
    def digest_node(node):
        content = []
        for name, value in sorted(node.items(), key=lambda item: item[0] + (b"/" if isinstance(item[1], dict) else b"")):
            mode, digest = (b"40000", digest_node(value)) if isinstance(value, dict) else value
            content.append(mode + b" " + name + b"\0" + digest)
        return object_digest(algorithm, b"tree", b"".join(content))
    if not file_count or digest_node(root).hex() != tree:
        raise ValueError("source Git tree mismatch")
    return {**result, "git_object_format": algorithm, "source_tree": tree,
            "verified_source_files": file_count, "independent_custody_verified": False,
            "production_release_authorized": False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("--kind", choices=PRODUCTS, required=True)
    p.add_argument("--commit", required=True)
    p.add_argument("--archive-sha256", required=True)
    p.add_argument("--tree", required=True)
    try:
        result = verify_source_tree(**vars(p.parse_args()))
    except (ValueError, OSError, KeyError, TypeError, RuntimeError, RecursionError, zipfile.BadZipFile) as exc:
        p.exit(1, "verification failed: " + str(exc) + "\n")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
