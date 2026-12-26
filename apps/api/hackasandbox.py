"""Read-only provenance check for the pinned HackaSandbox source import.

This module deliberately does not launch workers, contact the sandbox service,
or treat a source digest as a runtime or tenant-isolation attestation.
"""
import hashlib
import json
import stat
from pathlib import Path, PurePosixPath

SOURCE_ROOT = Path(__file__).resolve().parents[2] / "integrations" / "hackasandbox"
COMMIT = "5719add7fd01942e26dbe3ed96f03a20bec5f5fe"
REPOSITORY = "https://github.com/CodesbyFebin/HackAsandboX"
MANIFEST_SHA256 = "9bca230c3273bc7899e4d11a879f3f4e32ecd7f93863e00a5153899740b5034e"


def status(root=SOURCE_ROOT):
    """Return public provenance only, never local paths or service credentials."""
    out = {"name": "HackaSandbox Sovereign OS", "repository": REPOSITORY,
           "commit": COMMIT, "source_status": "unavailable",
           "verified_files": 0, "execution": "disabled", "runtime_connected": False}
    try:
        source = root / "source"
        manifest_path = root / "source-manifest.json"
        if root.is_symlink() or source.is_symlink() or manifest_path.is_symlink():
            raise ValueError("unexpected symlink")
        raw = manifest_path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA256:
            raise ValueError("manifest digest mismatch")
        manifest = json.loads(raw)
        if manifest["commit"] != COMMIT or manifest["repository"] != REPOSITORY:
            raise ValueError("unpinned manifest")
        for rel, expected in manifest["files"].items():
            path = PurePosixPath(rel)
            if path.is_absolute() or ".." in path.parts or not path.parts:
                raise ValueError("invalid path")
            candidate = source
            for part in path.parts:
                candidate = candidate / part
                if candidate.is_symlink():
                    raise ValueError("unexpected symlink")
            if not stat.S_ISREG(candidate.stat().st_mode):
                raise ValueError("not a regular file")
            digest = hashlib.sha256(candidate.read_bytes()).hexdigest()
            if digest != expected["sha256"]:
                raise ValueError("file digest mismatch")
        out.update(source_status="verified", verified_files=len(manifest["files"]))
    except (OSError, ValueError, KeyError, TypeError):
        # Preserve the existing catalog and authorization workflow even if the
        # source snapshot is missing or altered. Never fall back to execution.
        pass
    return out


if __name__ == "__main__":
    result = status()
    print(json.dumps(result, sort_keys=True))
    raise SystemExit(0 if result["source_status"] == "verified" else 1)
