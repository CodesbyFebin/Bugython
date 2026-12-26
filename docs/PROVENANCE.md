# Provenance — signed manifest and reproducible archive

Two scripts, no external signer:

```sh
python3 scripts/provenance.py make                 # -> release/provenance.signed.json
python3 scripts/provenance.py verify release/provenance.signed.json
python3 scripts/build_release.py --name Bugython-Ultimate-4.0-MAX-PRO-RC24-PREVIEW.zip
```

## Signed manifest (`bugython.provenance.v1`)

`make` hashes every shipped file (sorted by path), builds one manifest and signs it with
the Bugython Ed25519 key — the same OSRP primitives the receipts use.

| Field | Meaning |
| --- | --- |
| `files[]` | `{path, sha256, bytes}` for every file outside `.git`, `node_modules`, `__pycache__`, `release/` |
| `files_digest` | SHA-256 over the canonical file list |
| `sbom_sha256`, `catalog_digest` | the SBOM and the pinned workload catalog at signing time |
| `commit`, `created` | git HEAD and its commit time (not the wall clock — the manifest is reproducible) |

The signed file also carries `public_key`, so an offline verifier needs nothing else:
`verify` re-checks the signature, the digest of the file list, and every file on disk
(missing, changed and unlisted files are all reported).

**Trust note:** an embedded key proves integrity, not identity. To trust *who* signed,
compare the key with the published one (`GET /pubkey` on a running server).

## Reproducible archive

`build_release.py` writes a deterministic ZIP: entries sorted, timestamps fixed at
1980-01-01, permissions fixed (0755 for files with a shebang, 0644 otherwise), no
directory entries, deflate level 9. Building the same tree twice gives the same
SHA-256. The archive contains `SHA256SUMS` (per-file checksums) and the signed
provenance in `release/`.

## Not claimed

- No Sigstore / OIDC identity, no external timestamp authority (RFC 3161).
- `release/` is generated output and is covered by the archive's `SHA256SUMS`, not by
  the signed manifest.
- The manifest pins the tree, not the build machine.

### RC24.1 continuation: package input boundary

In a Git checkout, archive and manifest input is restricted to indexed files;
untracked local databases, keys, environment files, build caches and earlier
generated archives do not enter the package. Use a clean reviewed checkout for
a commit-bound release. Extracted trees use the explicit source directory
instead: use only a verified extraction, never a working runtime data directory.
Previous ZIPs, ZIP checksums under release/, and archive-generated SHA256SUMS
are excluded from the input inventory. The source archive can be built twice in
the same output directory without self-inclusion. The signed provenance file
from the preceding commit is historical; it cannot attest a later tree.
