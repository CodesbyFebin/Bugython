# RC22 — fail-closed evidence-byte verification (not execution qualification)

This increment depends on HackaSandbox integration branch
`feat/bugython-integration-rc21` at commit `546f922bd7637e003452cfb69756b2a89e660df2`.

The read-only integration principal may query its own `/v1/evidence/bugython/:taskId`
for exact byte verification. Bugython first independently checks the pinned Ed25519
receipt signature, project, task, SHA-1 source commit and specification digest. It
then re-hashes every returned UTF-8 artifact byte sequence, comparing size and SHA-256
with the signed manifest. Duplicate names, missing/extra artifacts, malformed
data, changed digest, failed decryption or inaccessible evidence fail closed:
the UI displays `unverified` and does not display an outcome.

This demonstrates a verified stored-artifact-to-signed-manifest relationship,
not a verified worker outcome, host isolation, approval to execute, or OSRP
execution chain. The upstream integration's generic worker deliberately
refuses to claim all `bugython-*` projects. No path is added to enable execution.
Provision the integration token and public key outside source. No production scans.

J01 remains blocked safely; J03 is implemented for stored UTF-8 artifacts subject to
independent CI. J02/J04/J05/J06/J07/J08/J09/J10/J11/J12 are not closed by this change.
