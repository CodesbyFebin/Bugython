#!/usr/bin/env python3
"""Signed, reproducible build provenance (RC30).

    python3 scripts/provenance.py make   [--root .] [--out release/provenance.signed.json]
    python3 scripts/provenance.py verify <file> [--root .] [--pubkey <hex>]

`make` hashes every file that ships in the release archive (sorted by path),
builds one manifest, and signs it with the Bugython Ed25519 key (the same OSRP
primitives the receipts use):

    {"schema": "bugython.provenance.v1", "files": [...], "files_digest": "...",
     "sbom_sha256": "...", "catalog_digest": "...", "commit": "..."}

The signed file carries the signer's public key so an offline verifier can check the
integrity of the tree without the keyring. That is a self-contained check: to trust
*who* signed it, compare the public key with the published one (GET /pubkey).
"""
import hashlib, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "apps", "api"))

SCHEMA = "bugython.provenance.v1"
EXCLUDE_DIRS = {".git", "node_modules", "__pycache__", ".pytest_cache", "release"}   # release/ = generated artifacts
EXCLUDE_SUFFIX = (".pyc", ".pyo")
ARCHIVE_META = {"SHA256SUMS"}          # added by build_release.py when the archive is written


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def tree_files(root):
    out = []
    for base, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDE_DIRS)
        for n in sorted(names):
            if n.endswith(EXCLUDE_SUFFIX):
                continue
            full = os.path.join(base, n)
            if os.path.islink(full) or not os.path.isfile(full):
                continue
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            with open(full, "rb") as fh:
                b = fh.read()
            out.append({"path": rel, "sha256": _sha_bytes(b), "bytes": len(b)})
    out.sort(key=lambda x: x["path"])
    return out


def manifest(root, commit=None, created=None):
    files = tree_files(root)
    files_digest = _sha_bytes(canonical(files).encode())
    sbom = os.path.join(root, "docs", "sbom.cdx.json")
    cat = os.path.join(root, "apps", "api", "workloads_catalog.json")
    return {
        "schema": SCHEMA,
        "product": "Bugython Ultimate 4.0 MAX PRO",
        "version": "4.0.0-maxpro",
        "commit": commit or _git_commit(root),
        "created": created or _fixed_time(root),
        "file_count": len(files),
        "files_digest": files_digest,
        "sbom_sha256": _sha_bytes(open(sbom, "rb").read()) if os.path.exists(sbom) else None,
        "catalog_digest": _sha_bytes(open(cat, "rb").read()) if os.path.exists(cat) else None,
        "files": files,
    }


def _git_commit(root):
    try:
        return subprocess.run(["git", "-C", root, "rev-parse", "HEAD"], capture_output=True, text=True,
                              timeout=20).stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def _fixed_time(root):
    """A reproducible timestamp: the commit time, not the wall clock."""
    try:
        t = subprocess.run(["git", "-C", root, "log", "-1", "--format=%cI"], capture_output=True, text=True,
                           timeout=20).stdout.strip()
        return t or "1970-01-01T00:00:00Z"
    except Exception:
        return "1970-01-01T00:00:00Z"


def sign(payload, key_pass=None):
    import app
    signed_payload = dict(payload)          # app.sign adds kid + v to the payload it signs
    digest, sig = app.sign(signed_payload)
    pub = app.public_hex()
    return {"payload": signed_payload, "sha256": digest, "signature": sig, "signing": "Ed25519",
            "public_key": pub}


def verify(signed, root, pubkey=None):
    """Returns (ok, problems). Checks the signature, the manifest digest and every file."""
    problems = []
    payload = signed.get("payload") or {}
    if payload.get("schema") != SCHEMA:
        problems.append("unexpected schema")
    pub = pubkey or signed.get("public_key")
    if not pub:
        problems.append("no public key to verify with")
    else:
        import app
        if not app.verify_receipt(signed, pub):
            problems.append("signature is invalid")
    files = payload.get("files") or []
    if _sha_bytes(canonical(files).encode()) != payload.get("files_digest"):
        problems.append("files_digest does not match the file list")
    on_disk = {f["path"]: f for f in tree_files(root)}
    listed = {f["path"]: f for f in files}
    for p, f in listed.items():
        g = on_disk.get(p)
        if not g:
            problems.append("missing file: " + p)
        elif g["sha256"] != f["sha256"]:
            problems.append("changed file: " + p)
    for p in on_disk:
        if p not in listed and p not in ARCHIVE_META:
            problems.append("unlisted file: " + p)
    return (not problems), problems[:50]


def main(argv):
    if len(argv) >= 2 and argv[1] == "make":
        root = ROOT
        out = os.path.join(ROOT, "release", "provenance.signed.json")
        if "--root" in argv:
            root = argv[argv.index("--root") + 1]
        if "--out" in argv:
            out = argv[argv.index("--out") + 1]
        signed = sign(manifest(root))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf-8") as fh:
            json.dump(signed, fh, indent=1, sort_keys=True)
            fh.write("\n")
        print("wrote %s (%d files, digest %s)" % (out, signed["payload"]["file_count"],
                                                   signed["payload"]["files_digest"][:16]))
        return 0
    if len(argv) >= 3 and argv[1] == "verify":
        path = argv[2]
        root = argv[argv.index("--root") + 1] if "--root" in argv else ROOT
        pub = argv[argv.index("--pubkey") + 1] if "--pubkey" in argv else None
        signed = json.load(open(path, encoding="utf-8"))
        ok, problems = verify(signed, root, pub)
        print("provenance verified: %d files, digest %s" % (signed["payload"]["file_count"],
                                                             signed["payload"]["files_digest"][:16]) if ok else "PROVENANCE FAILED")
        for p in problems:
            print(" -", p)
        return 0 if ok else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
