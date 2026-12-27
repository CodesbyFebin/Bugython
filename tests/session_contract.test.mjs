// Unit and loopback transport regression for the real frontend session contract.
import assert from "node:assert/strict";
import { createServer } from "node:http";
import { test } from "node:test";
import { isSessionIdentity, sameSessionIdentity, sessionDeadline } from "../apps/web/src/session.ts";

const me = { id: 1, email: "sponsor@fixture.invalid", tenant: "tenant-a", role: "sponsor" };

test("authenticated identity includes user, tenant, role and email", () => {
  assert.equal(isSessionIdentity(me), true);
  assert.equal(sameSessionIdentity(me, {...me}), true);
  for (const edit of [{id: 2}, {tenant:"tenant-b"}, {role:"admin"}, {email:"new@fixture.invalid"}])
    assert.equal(sameSessionIdentity(me, {...me, ...edit}), false);
});

test("missing and malformed identity cannot open the authenticated shell", () => {
  for (const identity of [null, {}, [], {...me, id: NaN}, {...me, tenant: ""}, {...me, role: "root"}])
    assert.equal(isSessionIdentity(identity), false);
});

test("deadline aborts a real incomplete loopback HTTP request", async () => {
  const server = createServer((_req, _res) => { /* intentionally stalled fixture */ });
  await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
  try {
    const deadline = sessionDeadline(100);
    try {
      await assert.rejects(fetch("http://127.0.0.1:" + server.address().port, {signal: deadline.signal}),
        error => error.name === "AbortError");
      assert.equal(deadline.signal.aborted, true);
    } finally { deadline.dispose(); }
  } finally {
    server.closeAllConnections();
    await new Promise(resolve => server.close(resolve));
  }
});

test("explicit cancellation aborts immediately and is idempotent", () => {
  const d = sessionDeadline(8000);
  d.cancel(); d.cancel(); d.dispose();
  assert.equal(d.signal.aborted, true);
});
