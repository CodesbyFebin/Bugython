#!/usr/bin/env python3
"""Verify committed image identities, optionally against immutable registry bytes."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = "https://registry-1.docker.io"
AUTH = "https://auth.docker.io/token"
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")
ROLES = {"web-build": "library/node", "application-runtime": "library/python",
         "sbom-scanner": "anchore/syft", "vulnerability-scanner": "anchore/grype"}


def validate_pins(data, dockerfile):
    if data.get("schema") != "bugython.container-pins.v1" or data.get("registry") != "registry-1.docker.io":
        raise ValueError("unexpected container pin schema or registry")
    images = data["images"]
    by_role = {image["role"]: image for image in images}
    if len(images) != len(ROLES) or set(by_role) != set(ROLES):
        raise ValueError("missing or duplicate image role")
    for role, repository in ROLES.items():
        image = by_role[role]
        platforms = image["linux_platforms"]
        if (image["repository"] != repository
                or not DIGEST.fullmatch(image["index_digest"])
                or not re.fullmatch(r"[A-Za-z0-9_.-]+", image["tag_at_resolution"])
                or "linux/amd64" not in platforms
                or set(platforms) - {"linux/amd64", "linux/arm64"}
                or not all(DIGEST.fullmatch(digest) for digest in platforms.values())):
            raise ValueError("invalid immutable image metadata: " + role)
    expected = []
    for role in ("web-build", "application-runtime"):
        item = by_role[role]
        expected.append(item["repository"].removeprefix("library/") + ":" +
                        item["tag_at_resolution"] + "@" + item["index_digest"])
        if set(item["linux_platforms"]) != {"linux/amd64", "linux/arm64"}:
            raise ValueError("missing supported Linux platform: " + role)
    actual = re.findall(r"(?mi)^\s*FROM\s+(\S+)(?:\s+AS\s+\S+)?\s*$", dockerfile)
    if actual != expected:
        raise ValueError("Dockerfile base pins do not exactly match the manifest")
    return by_role


def verify_manifest(image, raw, header):
    expected = image["index_digest"]
    computed = "sha256:" + hashlib.sha256(raw).hexdigest()
    if expected != computed or expected != header:
        raise ValueError("manifest digest mismatch: " + image["role"])
    index = json.loads(raw)
    if index.get("schemaVersion") != 2 or not isinstance(index.get("manifests"), list):
        raise ValueError("expected a multi-platform OCI/Docker image index")
    actual = {}
    for entry in index["manifests"]:
        platform = entry.get("platform", {})
        key = platform.get("os", "") + "/" + platform.get("architecture", "")
        if key not in image["linux_platforms"]:
            continue
        if key in actual:
            raise ValueError("ambiguous platform in image index: " + key)
        actual[key] = entry["digest"]
    if actual != image["linux_platforms"]:
        raise ValueError("platform manifest mismatch: " + image["role"])


def verify_registry(image):
    # The repository and registry are limited by validate_pins. No arbitrary URLs.
    repo = image["repository"]
    query = urlencode({"service": "registry.docker.io", "scope": "repository:" + repo + ":pull"})
    with urlopen(AUTH + "?" + query, timeout=30) as response:
        token = json.load(response)["token"]
    request = Request(REGISTRY + "/v2/" + repo + "/manifests/" + image["index_digest"],
                      headers={"Authorization": "Bearer " + token,
                               "Accept": "application/vnd.oci.image.index.v1+json, application/vnd.docker.distribution.manifest.list.v2+json"})
    with urlopen(request, timeout=30) as response:
        raw = response.read(4 * 1024 * 1024 + 1)
        if len(raw) > 4 * 1024 * 1024:
            raise ValueError("oversized image index")
        verify_manifest(image, raw, response.headers.get("Docker-Content-Digest"))
    print(image["role"] + ": " + image["index_digest"] + " verified")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", action="store_true", help="retrieve exact pinned OCI indices from Docker Hub")
    args = parser.parse_args()
    data = json.loads((ROOT / "docs/container-images.json").read_text())
    roles = validate_pins(data, (ROOT / "Dockerfile").read_text())
    if args.registry:
        for image in roles.values():
            verify_registry(image)
    else:
        print("All four immutable image references match the committed metadata")


if __name__ == "__main__":
    main()
