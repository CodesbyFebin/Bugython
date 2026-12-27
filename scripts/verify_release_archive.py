#!/usr/bin/env python3
"""Verify a Bugython source release without extraction, app imports or a keyring.

An embedded key establishes integrity only. Supply a separately obtained public
key to establish signer identity relative to that pin. No result from this
tool establishes runtime qualification, external timestamping, or release approval.
"""
import argparse
import hashlib
import json
import re
import stat
import sys
import zipfile
from pathlib import PurePosixPath
from archive_paths import portable_path, path_key
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

MAX_FILES = 10000
MAX_FILE_BYTES = 64 * 1024 * 1024
MAX_TOTAL_BYTES = 512 * 1024 * 1024
META = {"SHA256SUMS", "release/provenance.signed.json", "release/VERIFICATION.txt"}
HEX64 = re.compile(r"[0-9a-f]{64}\Z")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON member")
        result[key] = value
    return result


def reject_number(_):
    raise ValueError("non-integer JSON number")


def parse_json(data):
    return json.loads(data, object_pairs_hook=unique_object,
                      parse_float=reject_number, parse_constant=reject_number)


def safe_path(name):
    return portable_path(name)


def read_inventory(archive):
    infos = archive.infolist()
    require(0 < len(infos) <= MAX_FILES, "archive entry count outside bounds")
    require(sum(info.file_size for info in infos) <= MAX_TOTAL_BYTES, "archive exceeds size limit")
    seen = set()
    canonical_names = set()
    inventory = {}
    roots = set()
    for info in infos:
        name = info.filename
        require(safe_path(name) and name == info.orig_filename and not info.is_dir(),
                "unsafe/non-canonical archive path")
        require(name not in seen, "duplicate archive member")
        seen.add(name)
        key = path_key(name)
        require(key not in canonical_names, "case/Unicode-colliding archive member")
        canonical_names.add(key)
        require(len(PurePosixPath(name).parts) >= 2, "missing archive root")
        root, rel = name.split("/", 1)
        roots.add(root)
        mode = (info.external_attr >> 16) & 0xffff
        require(stat.S_IFMT(mode) in (0, stat.S_IFREG), "non-regular archive member")
        require(info.file_size <= MAX_FILE_BYTES, "archive member exceeds size limit")
        with archive.open(info) as fh:
            h = hashlib.sha256()
            actual = 0
            while True:
                chunk = fh.read(65536)
                if not chunk:
                    break
                actual += len(chunk)
                require(actual <= info.file_size, "archive member size mismatch")
                h.update(chunk)
        require(actual == info.file_size, "archive member size mismatch")
        inventory[rel] = (h.hexdigest(), actual, info)
    for key in canonical_names:
        parts = key.split("/")
        require(not any("/".join(parts[:i]) in canonical_names for i in range(1, len(parts))),
                "archive file/directory collision")
    require(len(roots) == 1 and len(inventory) == len(infos), "multiple archive roots or colliding paths")
    return inventory


def verify(path, trusted_key=None):
    with zipfile.ZipFile(path) as archive:
        entries = read_inventory(archive)
        require({"SHA256SUMS", "release/provenance.signed.json"} <= entries.keys(), "missing release metadata")
        sums = {}
        for line in archive.read(entries["SHA256SUMS"][2]).decode("utf-8").splitlines():
            require("  " in line, "invalid checksum record")
            expected, rel = line.split("  ", 1)
            require(HEX64.fullmatch(expected) and safe_path(rel) and rel not in sums,
                    "invalid or duplicate checksum record")
            sums[rel] = expected
        require(set(sums) == set(entries) - {"SHA256SUMS"}, "checksum manifest coverage mismatch")
        require(all(entries[rel][0] == expected for rel, expected in sums.items()), "checksum mismatch")

        signed = parse_json(archive.read(entries["release/provenance.signed.json"][2]))
        require(isinstance(signed, dict) and set(signed) == {"payload", "sha256", "signature", "signing", "public_key"},
                "unexpected provenance envelope")
        p = signed["payload"]
        require(isinstance(p, dict) and set(p) == {"schema", "product", "version", "commit", "created", "file_count",
                "files_digest", "sbom_sha256", "catalog_digest", "files", "kid", "v"}, "unexpected provenance fields")
        require(p["schema"] == "bugython.provenance.v1" and type(p["v"]) is int and p["v"] == 2
                and signed["signing"] == "Ed25519", "unsupported provenance version")
        require(p["product"] == "Bugython Ultimate 4.0 MAX PRO", "unexpected product identity")
        require(isinstance(p["commit"], str) and re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", p["commit"]),
                "invalid commit identity")
        key = signed["public_key"]
        require(isinstance(key, str) and HEX64.fullmatch(key) and p["kid"] == key[:16], "invalid signing key identifier")
        if trusted_key is not None:
            require(isinstance(trusted_key, str) and HEX64.fullmatch(trusted_key) and trusted_key == key,
                    "separately pinned signing key mismatch")
        raw = canonical(p)
        require(digest(raw) == signed["sha256"], "signed payload digest mismatch")
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(key)).verify(bytes.fromhex(signed["signature"]), raw)

        files = p["files"]
        require(isinstance(files, list) and type(p["file_count"]) is int and p["file_count"] == len(files)
                and digest(canonical(files)) == p["files_digest"], "signed manifest count or digest mismatch")
        listed = set()
        for f in files:
            require(isinstance(f, dict) and set(f) == {"path", "sha256", "bytes"}, "invalid signed file record")
            rel = f["path"]
            require(safe_path(rel) and rel not in listed and rel not in META and rel in entries
                    and type(f["bytes"]) is int and f["bytes"] >= 0
                    and (f["sha256"], f["bytes"]) == entries[rel][:2], "signed file mismatch")
            listed.add(rel)
        require(listed == set(entries) - META, "unsigned or missing source file")
        for field, rel in (("sbom_sha256", "docs/sbom.cdx.json"),
                           ("catalog_digest", "apps/api/workloads_catalog.json")):
            require(rel in listed and p[field] == entries[rel][0], field + " mismatch")
        return {"commit": p["commit"], "signed_files": len(listed), "checksums": len(sums),
                "signer": "matches independent pin" if trusted_key is not None else "embedded key only",
                "unsigned_notes": sorted(set(entries) & {"release/VERIFICATION.txt"}),
                "runtime_qualified": False, "release_approved": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--trusted-key", help="separately obtained lowercase Ed25519 public key hex")
    mode.add_argument("--integrity-only", action="store_true", help="use embedded key; no independent signer trust")
    args = parser.parse_args(argv)
    try:
        result = verify(args.archive, args.trusted_key)
    except Exception as exc:
        print("FAIL: " + (str(exc) or type(exc).__name__), file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
