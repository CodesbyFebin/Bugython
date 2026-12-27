# RC36 — concurrent PR #6 protocol review (unqualified)

The initial PR #6 tip `cc497ae4b5eb307fc429816e03155a284a46f45c3d2a3201479ab693dd8ca9e7` was consolidated via PR #5. During the main merge the branch advanced to `e783e34087e1cdd58fd962249e212a9748c27cb90070c85c8e69a58c51ad50b8` (two additional commits). The later protocol implementation is **not activated**. Its complete source, generated SDK/OpenAPI changes, provenance material, and test history are retained in the original Git ancestry. Identical protocol implementation/test/document text is included under `docs/design-reference/rc36-protocol-preview` for non-executable review. The active main source tree from `56b34e4c6c61ad5e10102704903a17fbfff4304b2b305688ae8414472abac8d8` is retained, not overwritten by the older branch.

## Verified source inspection findings (activation blockers)

| ID | Finding | Required qualification before enabling |
| --- | --- | --- |
| P6-01 | Identity, scope and tool lookups bypass tenant equality for the admin role. | Apply tenant binding uniformly and test cross-tenant admin denial. |
| P6-02 | Protocol schema creation is skipped for PostgreSQL; new tables are not in the existing schema/backup inventory. | Real migrations, transaction tests, staged upgrade/restore and disaster recovery. |
| P6-03 | Scope issuance/authorization does not implement all declared constraints (exact scoped tool authorization, rate limits, kill conditions, finite nonnegative costs, atomic budget accounting). | Defensive read-only scope policy and fail-closed enforcement; independently tested concurrency and revocation. |
| P6-04 | Delegated identity tools are not constrained to parent grants, and ancestor revocation is not fully enforced. | Non-escalating delegation with recursive validity, revocation and ownership checks. |
| P6-05 | Receipt bundle verification accepts a bounded suffix without a separately trusted expected checkpoint; the branch CLI changes must be reconciled with the stronger existing offline verifier. | Verify full chain or explicitly labelled segment against external trust pins/checkpoint; prove historical key compatibility. |
| P6-06 | Database changes and receipt indexing lack an independently qualified atomic recovery path; local compliance summaries do not establish legal compliance. | Verify atomicity with actual SQLite/PostgreSQL, backup inventory, truthful evidence labels and independent review. |

No new runtime endpoints, generated production SDK interfaces, migration, executable prototype, or stale provenance is adopted from these two later commits. The existing 62 modules, historical receipts, read-only scope and fail-closed integrated execution boundary remain unchanged. This is a source-history reconciliation, not a claim that these new prototype functions have passed tests or been deployed. Reopen qualification of the prototype in a new review branch before any activation.

Source: https://github.com/CodesbyFebin/Bugython/tree/e783e34087e1cdd58fd962249e212a9748c27cb90070c85c8e69a58c51ad50b8
