# OSRP Verifier v1.2
Open Security Receipt Protocol reference core. Signatures prove integrity and
issuer identity, not that a claim is true.
Canonical receipt.py uses RFC 8785 canonicalization with legacy verification.
No receipt_1.py duplicate in this package.
Run: python3 -m unittest discover -s osrp -v
Verify: python3 osrp/cli.py verify receipt.json
MCP read-only tools: python3 mcp/server.py
Pure Python Ed25519 is reference code, not constant-time production crypto.
CVSS 4.0 parser included, scoring pending qualified table. RFC 3161 pending.
