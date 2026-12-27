# OSRP schema alignment
Blueprint camelCase fields schema, receiptId, tenantId, authorization.scopeId,
policyDigest, subject.assetId, evidence.manifestDigest and decision are supported
as payload fields. Envelope remains payload, receipt_hash and signature_hex for
historical compatibility. Canonicalization is RFC 8785 for new receipts, legacy
canonical receipts still verify. RFC 3161 trusted timestamps are pending.
