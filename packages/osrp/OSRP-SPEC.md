# OSRP v1, Open Security Receipt Protocol (draft, naming/trademark check pending)
Envelope: payload, receipt_hash (SHA-256 of canonical payload), signature_hex (Ed25519).
Payload: osrp_version, receipt_type, receipt_id, issued_at, prev_hash, issuer
(key_id, public_key_hex, algorithm), plus type fields: authorization policy digest,
target identity/version, evidence artifact hashes, execution attestation,
privacy-preserving researcher reference, validation decision, CVSS severity,
remediation fix commit and regression result, lifecycle references.
Types: vulnerability, adjudication, appeal, remediation, credential, ai_decision,
lifecycle, authorization. Revocation and supersession are new lifecycle receipts
referencing the original hash. Originals are never mutated.
Canonical form: JSON, sorted keys, no insignificant whitespace, UTF-8.
A signature proves integrity and signer identity. It does not prove the security
claim is true. Independent validation and trustworthy evidence remain essential.
