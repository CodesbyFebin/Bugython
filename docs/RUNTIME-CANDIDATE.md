# RC30.5 Linux x86_64 full-stack runtime candidate — not release approval

The candidate ZIP contains the exact committed source, built SPA, six pinned
CPython 3.12 runtime wheels, source SBOM and release-verification scripts.
It requires a locally installed CPython 3.12 with venv/pip on Linux x86_64
(glibc >= 2.34). Node/npm are not needed at startup. An optional PostgreSQL
server, production signing keys and any model assets are operator-supplied.
No real offensive runtime is enabled. The historical signed source preview is
retained as historical evidence; its signature does not cover this bundle.

Use the verifier from a separately trusted checkout of the matching commit:

```sh
python3 scripts/runtime_bundle.py verify "$ZIP" --sha256 "$PINNED_SHA256" --commit "$COMMIT" --extract ./runtime-test
cd runtime-test
export BUGYTHON_KEY_PASS  # set a fresh secret in your shell first
bash scripts/start-runtime.sh
```

The startup script uses pip's no-index and require-hashes modes. Startup binds
to loopback by default. Never reuse the smoke-test signing key in operation.
The manifest and external SHA-256 protect content integrity; verify the
independent GitHub workflow attestation separately where it exists.

The dedicated runtime-candidate workflow makes two fresh checkout builds, checks
archive equality, verifies and extracts a candidate, and tests homepage and
anonymous rejection. Source dependency inventory is not a deployed operating
system SBOM. Container digests identify registry image indexes, not installed
OS package attestations. Human accessibility, independent signer/checkpoint
custody, real multi-model evaluation, and complete production qualification
remain open. No artifact is labelled FINAL or published as a release.
