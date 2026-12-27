#!/usr/bin/env bash
# Build local images for inspection; do not push an image or execute a workload.
set -euo pipefail
cd "$(dirname "$0")/.."
sha=$(git rev-parse HEAD)
[[ "$sha" =~ ^[0-9a-f]{64}$ ]]
out=$(realpath -m "${1:-image-evidence}")
mkdir -p "$out"
scratch=$(mktemp -d)
chmod 755 "$scratch"
container="bugython-image-smoke-${sha:0:12}"
volume="${container}-data"
cleanup() {
  docker rm -f "$container" >/dev/null 2>&1 || true
  docker volume rm "$volume" >/dev/null 2>&1 || true
  rm -rf "$scratch"
}
trap cleanup EXIT
printf '%s\n' "$sha" > "$out/source-commit.txt"
python3 scripts/verify_container_pins.py --registry | tee "$out/registry-verification.txt"
cp docs/container-images.json "$out/container-images.json"
readarray -t scanners < <(python3 - <<'PY'
import json
images={i["role"]: i for i in json.load(open("docs/container-images.json"))["images"]}
for role in ("sbom-scanner", "vulnerability-scanner"):
    i=images[role]
    print(i["repository"]+"@"+i["index_digest"])
PY
)
syft="${scanners[0]}"
grype="${scanners[1]}"
docker pull "$syft"
docker pull "$grype"
docker run --rm --network none -e SYFT_CHECK_FOR_APP_UPDATE=false "$syft" version > "$out/syft-version.txt"
docker run --rm --network none -e GRYPE_CHECK_FOR_APP_UPDATE=false "$grype" version > "$out/grype-version.txt"
docker build --pull --target web -t "bugython-web-build:$sha" .
docker build --pull -t "bugython-runtime:$sha" .
# Examine only an isolated loopback service; no host ports, no Docker socket,
# no live workload, no external target, and only ephemeral database/key state.
pass=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
docker volume create "$volume" >/dev/null
docker run -d --name "$container" --network none --cap-drop ALL --security-opt no-new-privileges \
  -v "$volume:/data" --tmpfs /tmp:rw,nosuid,nodev,size=64m \
  -e HOST=127.0.0.1 -e BUGYTHON_KEY_PASS="$pass" "bugython-runtime:$sha" >/dev/null
unset pass
ready=0
for _ in $(seq 1 30); do
  if docker exec "$container" python -c 'import urllib.request,json; assert json.load(urllib.request.urlopen("http://127.0.0.1:8787/health",timeout=2))["ok"]' 2>/dev/null; then ready=1; break; fi
  sleep 1
done
[[ "$ready" == 1 ]]
docker exec "$container" python -c 'import urllib.request; assert urllib.request.urlopen("http://127.0.0.1:8787/",timeout=2).status == 200'
docker exec "$container" python -c 'import urllib.request,urllib.error
try:
    urllib.request.urlopen("http://127.0.0.1:8787/exec/runtime",timeout=2)
except urllib.error.HTTPError as e:
    assert e.code == 401
else:
    raise SystemExit("anonymous protected request unexpectedly succeeded")'
docker exec "$container" python apps/api/hackasandbox.py > "$out/frozen-source-verification.json"
docker exec "$container" test -s /app/database/migrations/postgres/001_schema.sql
# Exercise the actual image Git executable, configured storage root and backup helper.
docker exec "$container" python -c 'import sys; sys.path.insert(0,"/app/apps/api"); import agentgit; assert agentgit.ROOT == "/data/agentgit"; print(agentgit.ROOT)'
docker exec "$container" sh -lc 'mkdir -p /tmp/git-smoke /data/agentgit/tenant && git -C /tmp/git-smoke init -b main >/dev/null && git -C /tmp/git-smoke config user.name "Image Smoke" && git -C /tmp/git-smoke config user.email "image-smoke@localhost" && echo persistent-volume-proof > /tmp/git-smoke/proof.txt && git -C /tmp/git-smoke add proof.txt && git -C /tmp/git-smoke commit -m "persistent volume proof" >/dev/null && git clone --bare /tmp/git-smoke /data/agentgit/tenant/smoke.git >/dev/null 2>&1'
docker exec "$container" git --git-dir=/data/agentgit/tenant/smoke.git fsck --full
docker exec "$container" python /app/scripts/git_storage_backup.py backup --root /data/agentgit --out /data/agentgit-recovery.tar.gz > "$out/git-volume-backup.json"
docker exec "$container" python /app/scripts/git_storage_backup.py verify --archive /data/agentgit-recovery.tar.gz > "$out/git-volume-verify.json"
docker rm -f "$container" >/dev/null
# A new container with the same named volume must recover the original refs and objects.
pass=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
docker run -d --name "$container" --network none --cap-drop ALL --security-opt no-new-privileges \
  -v "$volume:/data" --tmpfs /tmp:rw,nosuid,nodev,size=64m \
  -e HOST=127.0.0.1 -e BUGYTHON_KEY_PASS="$pass" "bugython-runtime:$sha" >/dev/null
unset pass
ready=0
for _ in $(seq 1 30); do
  if docker exec "$container" python -c 'import urllib.request,json; assert json.load(urllib.request.urlopen("http://127.0.0.1:8787/health",timeout=2))["ok"]' 2>/dev/null; then ready=1; break; fi
  sleep 1
done
[[ "$ready" == 1 ]]
docker exec "$container" git --git-dir=/data/agentgit/tenant/smoke.git fsck --full
docker exec "$container" git --git-dir=/data/agentgit/tenant/smoke.git show refs/heads/main:proof.txt | grep -qx persistent-volume-proof
docker exec "$container" python /app/scripts/git_storage_backup.py verify --archive /data/agentgit-recovery.tar.gz > "$out/git-volume-after-restart.json"
printf '%s\n' 'network none; /health 200; / 200; anonymous /exec/runtime 401; frozen historical source verified; PostgreSQL migration present; Git bare repo and verified archive survived container replacement on named /data volume' > "$out/startup.txt"
docker rm -f "$container" >/dev/null

for role in web-build application-runtime; do
  if [[ "$role" == web-build ]]; then image="bugython-web-build:$sha"; else image="bugython-runtime:$sha"; fi
  docker image inspect "$image" > "$out/$role.image.json"
  docker save "$image" -o "$scratch/$role.tar"
  chmod 644 "$scratch/$role.tar"
  (cd "$scratch" && sha256sum "$role.tar") > "$out/$role.archive.sha256"
  # Scan immutable local archives, not a mutable remote image; no Docker socket in scanners.
  docker run --rm --network none -e SYFT_CHECK_FOR_APP_UPDATE=false \
    -v "$scratch:/images:ro" "$syft" scan "docker-archive:/images/$role.tar" -o syft-json > "$out/$role.syft.json"
  docker run --rm --network none -e SYFT_CHECK_FOR_APP_UPDATE=false \
    -v "$scratch:/images:ro" "$syft" scan "docker-archive:/images/$role.tar" -o cyclonedx-json@1.6 > "$out/$role.cdx.json"
done

# Both raw scan reports are retained even if the vulnerability threshold fails.
# DB updates are required; do not suppress scanner errors or vulnerability findings.
scan_status=0
for role in web-build application-runtime; do
  if docker run --rm -e GRYPE_CHECK_FOR_APP_UPDATE=false -e GRYPE_DB_AUTO_UPDATE=true -e GRYPE_DB_REQUIRE_UPDATE_CHECK=true -e GRYPE_DB_VALIDATE_AGE=true -e GRYPE_DB_VALIDATE_BY_HASH_ON_START=true \
    -v "$out:/evidence:ro" "$grype" "sbom:/evidence/$role.syft.json" -o json --fail-on high > "$out/$role.vulnerabilities.json"; then
    :
  else
    scan_status=1
  fi
done
summary_status=0
python3 scripts/check_image_evidence.py "$out" || summary_status=1
(cd "$out" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
(( scan_status == 0 && summary_status == 0 ))
