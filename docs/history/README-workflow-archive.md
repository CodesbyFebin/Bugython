# BugBountython (full-stack core)
Status: local/private pilot. Not production-qualified. Rewards are records only; no money moves.

    pip install cryptography
    python3 backend/server.py                      # http://127.0.0.1:8787
    python3 backend/server.py add-sponsor sponsor@x.io
    python3 backend/server.py add-judge judge@x.io sponsor@x.io
    python3 -m unittest discover -s backend
    python3 backend/verify.py receipt.json PUBKEY   # get PUBKEY from /pubkey via a trusted channel

Receipts use Ed25519 over RFC 8785 style canonical JSON (limited test vectors). Authorization, enrollment, submission and decision receipts form one per-sponsor event log.
`legacy/` holds the original React source and images (not wired to this backend).
Not built: labs, AI inference, MFA/OIDC, PostgreSQL, TLS and most of the 40-module blueprint.

## RC4.4
Back up the database and key files before upgrading. Set BUGBOUNTYTHON_KEY_PASS to encrypt keys (set it before first run).
New challenges are pending until the operator runs `server.py approve ID`. Also: `rotate-key`, `revoke-key KID`, `export SPONSOR_EMAIL`.
Revoking a key invalidates every receipt it signed (there are no trusted timestamps yet).
Canonicalization is now RFC 8785; RC4.3 receipts still verify.

## RC4.4.1
BUGBOUNTYTHON_KEY_PASS is now required everywhere. Upgrading sets unapproved live challenges back to pending: run `server.py approve ID`.

## Workflow
Approve (operator) > join > report > judge decision > sponsor records fix commit > judge attests retest > researcher gets a credential.
The retest is a human attestation: no code is executed and the commit is not checked against a repository.

## RC4.5 (partial)
Upgrading returns live challenges to pending; approve them again. Keep `server.py checkpoint SPONSOR` output somewhere separate.
Records made before the upgrade are not in the event log.
