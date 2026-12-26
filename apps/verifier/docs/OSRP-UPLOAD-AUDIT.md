# OSRP upload audit
Uploaded files: OSRP-SCHEMA-NOTES.md, test-vectors.json, init.py, cli.py,
cvss4.py, jcs.py, receipt_1.py, receipt.py, test_blueprint.py, test_osrp.py.
Canonical decision: receipt_1.py content is the current receipt.py. It adds
RFC 8785 canonicalization, schema osrp/v1, expanded receipt types including
checkpoint and key_rotation, and legacy canonical verification. Uploaded
receipt.py is the older legacy version and is preserved for reference only.
All other uploaded files match protocol-core exactly.
Missing from upload: trust.py, manifests, docs/openapi.json, release/sbom and
mcp server, so test_blueprint cannot run from the upload alone. As uploaded,
test_osrp passes 7/7 and test_blueprint fails to import osrp.trust. With
canonical receipt and missing pieces supplied, tests pass 15/15. CLI verifies
the positive test vector and rejects the tampered negative vector.
Caution: pure Python Ed25519 is a reference implementation, not constant-time
production cryptography. Use an audited library for production signing.
CVSS 4.0 scoring remains pending qualified macrovector table. RFC 3161 pending.
