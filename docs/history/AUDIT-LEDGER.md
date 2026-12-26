# Ledger at RC4.4
Fixed, with tests: B02 B07 B09 B10 B12 B15 B17 B18; C01 C04 C07 C08 C09 C10 C11.
Fixed earlier, partly covered by tests: B01 B05 B06 B11.
Partial: B03 (no default secret; key unencrypted unless passphrase set), B04 (server lock), B08/C02 (operator approval, no domain-ownership proof),
B13, B14, B16, B19 (no account recovery), B20 (versioned migration, FKs on ledger/decisions/authorizations only),
C03 (passphrase optional on localhost), C05 (rewards inside signed decision; decisions not chained), C06 (manual expected head),
C12 (signature, trusted keys, chain; not authorization or lifecycle).
Open: RFC 3161 timestamps.
N01-N12 map: N01=C01 N02=B08 N03=B15 N05=C09 N06=C08 N07=B09 N08=B19 N09=B17 N10=B18 N11=B12 N12=B07. N04 is new.
A01-A25: see AUDIT-REMEDIATION.md (not re-verified at RC4.4).

## RC4.4.1
Fixed with tests (test_e.py): E01 E02 E04 E05 E07 E08 E10 E14. E03 fixed by removing the second transaction.
Partial: E06 (lock file, no contention test), E09 (decisions exported but unchained, so an omitted one is undetected),
E13 (fallback limited to receipts without "v"), E15 (versions pinned; no hashes or image digest).
Open: E11, E12. D01-D20 not received.

## RC4.5 (partial)
Fixed with tests (test_f.py): F01 F02 F04 F05 F08 F09, F06/F07 (version and key id). F10 wording updated.
F01 needs an externally kept count and head. F03 open: no proof of asset ownership.
Also open: E11 E12, PostgreSQL, backups, RFC 3161, reward/remediation/credential events.
