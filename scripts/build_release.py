#!/usr/bin/env python3
"""Deterministic release archive (RC30).

    python3 scripts/build_release.py --name Bugython-Ultimate-4.0-MAX-PRO-RC24-PREVIEW.zip

Builds a reproducible ZIP of the tree: entries sorted by path, fixed timestamps
(1980-01-01 00:00:00), fixed permissions (0755 for files with a shebang, 0644
otherwise), no extra fields, no directory entries. Builds the same tree twice and
the archive hash is identical.

Writes:  <name>            the archive (in --out, default ./release)
         <name>.sha256     its checksum
         <archive>/SHA256SUMS   per-file checksums inside the archive
"""
import hashlib, os, subprocess, sys, zipfile
from archive_paths import EXCLUDED_DIRS, sensitive, portable_path, path_key

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXCLUDE_DIRS = EXCLUDED_DIRS
EXCLUDE_SUFFIX = (".pyc", ".pyo")
FIXED_TIME = (1980, 1, 1, 0, 0, 0)


def files(root):
    """Source checkout: select indexed files, never local databases or secrets.

    Extracted source and tiny test trees use a conservative walk. Generated ZIP
    artifacts and their checksum files must never be inputs to themselves.
    """
    if os.path.exists(os.path.join(root, ".git")):
        paths = subprocess.run(["git", "-C", root, "ls-files", "-z"], check=True,
                               capture_output=True).stdout.split(b"\0")
        candidates = [os.fsdecode(p) for p in paths if p]
    else:
        candidates = []
        for base, dirs, names in os.walk(root):
            dirs[:] = sorted(d for d in dirs if d not in EXCLUDE_DIRS)
            for name in names:
                candidates.append(os.path.relpath(os.path.join(base, name), root))
    out = []
    seen = set()
    for candidate in candidates:
        rel = candidate.replace(os.sep, "/")
        full = os.path.join(root, candidate)
        if (rel == "SHA256SUMS" or rel.endswith(EXCLUDE_SUFFIX)
                or (rel.startswith("release/") and rel.endswith((".zip", ".zip.sha256")))):
            continue
        if sensitive(rel):
            if os.path.exists(os.path.join(root, ".git")):
                raise ValueError("tracked credential/runtime path must be reviewed: " + rel)
            continue
        if not portable_path(rel) or path_key(rel) in seen:
            raise ValueError("unsafe or colliding release path: " + rel)
        seen.add(path_key(rel))
        if os.path.islink(full) or not os.path.isfile(full):
            if os.path.exists(os.path.join(root, ".git")):
                raise ValueError("missing or non-regular tracked source: " + rel)
            continue
        out.append(rel)
    return sorted(out)


def _mode(full):
    with open(full, "rb") as fh:
        head = fh.read(2)
    if head == b"#!":
        return 0o755
    return 0o644


def build(root, name, out_dir):
    if not name.endswith(".zip") or os.path.basename(name) != name or name in (".zip", "..zip"):
        raise ValueError("a plain ZIP filename is required")
    top = os.path.splitext(name)[0]
    archive = os.path.realpath(os.path.join(out_dir, name))
    rels = [rel for rel in files(root) if os.path.realpath(os.path.join(root, rel)) not in
            (archive, archive + ".sha256")]
    sums = []
    for rel in rels:
        with open(os.path.join(root, rel), "rb") as fh:
            sums.append("%s  %s" % (hashlib.sha256(fh.read()).hexdigest(), rel))
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, name)
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for rel in rels:
            full = os.path.join(root, rel)
            zi = zipfile.ZipInfo(top + "/" + rel, date_time=FIXED_TIME)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = _mode(full) << 16
            zi.create_system = 3
            with open(full, "rb") as fh:
                z.writestr(zi, fh.read(), compresslevel=9)
        zi = zipfile.ZipInfo(top + "/SHA256SUMS", date_time=FIXED_TIME)
        zi.compress_type = zipfile.ZIP_DEFLATED
        zi.external_attr = 0o644 << 16
        zi.create_system = 3
        z.writestr(zi, ("\n".join(sums) + "\n").encode(), compresslevel=9)
    with open(path, "rb") as fh:
        digest = hashlib.sha256(fh.read()).hexdigest()
    with open(path + ".sha256", "w", encoding="utf-8") as fh:
        fh.write("%s  %s\n" % (digest, name))
    return path, digest, len(rels) + 1


def main(argv):
    name = "Bugython-Ultimate-4.0-MAX-PRO-RC24-PREVIEW.zip"
    out = os.path.join(ROOT, "release")
    if "--name" in argv:
        name = argv[argv.index("--name") + 1]
    if "--out" in argv:
        out = argv[argv.index("--out") + 1]
    path, digest, n = build(ROOT, name, out)
    print("wrote %s (%d entries)" % (path, n))
    print("sha256", digest)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
