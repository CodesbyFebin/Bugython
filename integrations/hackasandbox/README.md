# HackaSandbox — pinned source import

Bugython's AGENT · ATTACK · DEFEND · SECURE architecture keeps HackaSandbox as
a separately maintained execution component. This integration imports its full
tracked source, not a recreated product and not an independently qualified
runtime.

## Provenance

- Uploaded `HackAsandboX-main.zip` SHA-256:
  `979053792404f0db2a25850973d6c45c1ab7a97001de34d69c1086feb80e0bb2`.
- All 252 files in that archive match upstream main
  `ced9cc9f963923505d621af626c516f3e1339022` byte-for-byte.
- Imported descendant: `5719add7fd01942e26dbe3ed96f03a20bec5f5fe`
  (RC6D). This keeps all 252 upstream paths, updates 33 files and adds 25,
  totaling 277 files. This is not the latest moving branch tip.
- Verified historical upstream runs:
  [portal](https://github.com/CodesbyFebin/HackAsandboX/actions/runs/51878386756)
  and [infrastructure qualification](https://github.com/CodesbyFebin/HackAsandboX/actions/runs/51878386742).
- Git object formats differ (Bugython SHA-256, upstream SHA-1); the exact
  tracked tree was imported with git archive rather than an incompatible
  gitlink or unrelated-history merge. The source manifest pins each file's
  SHA-256 and original Git mode. Upstream licenses and notices are retained.
- No edits were made inside the imported source. Its nested workflow files
  are retained as source, not active Bugython workflows.

Verify the pinned bytes locally:

```sh
python3 apps/api/hackasandbox.py
```

The existing authenticated GET /labs endpoint reports the verified source,
file count and execution status. CyberLab displays this information.
Missing or altered files cannot produce a verified status. This is not a
signature or proof of execution; the manifest hash is a code-level pin.

## Boundary

Bugython's existing authorization, joined challenge checks, and tenant
data stay in its backend. HackaSandbox retains independent data, credentials,
keys, licenses, and service configuration. No Bugython token is forwarded,
no network target is contacted, no arbitrary command or agent is run.
The imported service is not launched by Bugython's start script or Docker
container. Lab sessions remain authorization records only.

The upstream rootless isolation evidence is historical and does not qualify
this combined platform. A separate release gate must independently prove
tenant mapping, signed authorization matching, workload scope, egress denial,
resource limits, cleanup, fencing, and receipt compatibility before enabling
even an explicitly authorized isolated lab.

The upstream source contains its separate dependency lockfiles and SBOM
evidence. The existing Bugython SBOM covers Bugython only, not the aggregate
distribution. Combined SBOM/provenance, runtime qualification, and the
independent security assessment remain open.

## Local upstream checks

Run the deterministic control-plane tests without launching a worker or
installing the full upstream frontend:

```sh
cd integrations/hackasandbox/source
node --experimental-strip-types --test sovereign/tests/{control,hardening,jolt,modules,workspaces}.test.mjs
```

The PostgreSQL mirror suite additionally requires upstream dependencies
and a real dedicated PostgreSQL test database; do not report it as passing
from this smaller suite.
