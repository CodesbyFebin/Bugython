# Bugython receipt protocol v1 — prompts 1-10 (additive slice)

New module `apps/api/protocol.py`; no existing route or collection changed.

| Prompt | Endpoint(s) | Table(s) |
| --- | --- | --- |
| 1 ReceiptChain | `GET /receipts`, `GET /receipts/{id}`, `GET /receipts/types`, `GET /receipts/export`, `POST /receipts/verify`, `POST /receipts/anchor`, `GET /receipts/anchors` | `receipt_index`, `receipt_anchors` (receipts stay in `events`) |
| 3 Identity | `POST /identity/agents`, `GET /identity/agents`, `GET /identity/agents/{id}`, `POST /identity/agents/{id}/delegate`, `POST /identity/agents/{id}/revoke` | `agent_identities` |
| 4 ScopeGuard | `POST /scope/tokens`, `GET /scope/tokens`, `GET /scope/tokens/{id}`, `POST /scope/authorize` | `scope_tokens` |
| 5 MCP gateway | `POST /mcp/servers`, `GET /mcp/tools`, `POST /mcp/tools/{id}/check` | `mcp_servers`, `mcp_tools` |
| 7 Import | `POST /imports/sarif` | `import_findings` |
| 9 ASI pack | `GET /asi/pack`, `POST /asi/evaluate` | `asi_results` |
| 10 Compliance | `GET /compliance/pack?framework=dpdp|certin|eu-ai-act` | reads `receipt_index` |

Rules kept from the master prompt: receipts go through `app.Store.emit()` into the existing
per-tenant hash chain; scope is enforced in code (default deny, destructive tools refused,
budget cap, expiry); every state change is receipted; tables are new; OpenAPI (186 paths /
207 operations) and the SDK were regenerated; `apps/api/test_protocol.py` adds 12 tests.

Not done in this slice: prompt 2 (offline bundle CLI beyond `/receipts/verify`), prompt 6
(BLACKBOARD guardian kill switch), prompt 8 (retest gating of payout — `/retest` already exists).
