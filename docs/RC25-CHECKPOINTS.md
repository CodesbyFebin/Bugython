# RC25 / RC27 — Signed tenant checkpoints and rollback detection

A checkpoint is a signed claim: *tenant T had N events and the Nth had hash H at time t*.
Kept outside the database (a file, another host, a ticket), it turns a silent rollback or
a rewritten event log into something you can detect.

| Endpoint | Who | What |
| --- | --- | --- |
| `POST /checkpoints` | tenant staff | sign a checkpoint of the current chain head |
| `GET /checkpoints` | tenant | list retained checkpoints |
| `POST /checkpoints/<id>/verify` | tenant | compare with the live chain |

`verify` answers three questions:

1. **signature** — the checkpoint is an OSRP receipt signed with the Bugython Ed25519 key,
   and its payload must match the stored `count` / `head` / `tenant`;
2. **rewrite** — the live event at position `count` must still have hash `head`
   (`rewritten: the event at position N no longer matches the checkpointed head`);
3. **rollback** — the live chain must not be shorter than the checkpoint
   (`rollback: the live chain has X events, the checkpoint recorded N`).

New events after the checkpoint keep it valid (`behind` reports how many arrived).

Checkpoints do not lock the chain and do not replace a backup: they are the independent
evidence that the chain you restore is the chain you had. Export one to another system
to make the comparison genuinely independent.

```sh
curl -s -XPOST $API/checkpoints -H "Authorization: Bearer $TOKEN"      # {"count": 12, "head": "…", "receipt": …}
curl -s -XPOST $API/checkpoints/1/verify -H "Authorization: Bearer $TOKEN"
```
