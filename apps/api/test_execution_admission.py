"""RC25: single-use, leased, fenced admission on top of the signed preflight."""
import time

import test_execution_authorization as preflight


class Admission(preflight.Authorization):
    def admit(self, a, key="k1", token=None):
        return self.q("/execution-admission/admit",
                      {"approval_id": a["id"], "receipt_sha256": a["receipt"]["sha256"], "idempotency_key": key},
                      token or self.sp)

    def test_admit_is_single_use_and_idempotent(self):
        _, a = self.issued()
        st, adm = self.admit(a)
        self.assertEqual(st, 201, adm)
        self.assertEqual(adm["state"], "leased")
        self.assertEqual(adm["lease_epoch"], 1)
        self.assertTrue(adm["lease_token"])
        self.assertFalse(adm["execution_enabled"])
        # same idempotency key -> the same admission and the same lease
        st2, again = self.admit(a)
        self.assertEqual(st2, 200)
        self.assertEqual(again["id"], adm["id"])
        self.assertEqual(again["lease_token"], adm["lease_token"])
        self.assertTrue(again["replayed"])
        # a different key cannot admit the same approval twice
        st3, err = self.admit(a, key="k2")
        self.assertEqual(st3, 400)
        self.assertIn("already been admitted", err["error"])

    def test_a_bad_approval_cannot_be_admitted(self):
        _, a = self.issued()
        st, _ = self.q("/execution-admission/admit",
                       {"approval_id": a["id"], "receipt_sha256": "0" * 64, "idempotency_key": "kb"}, self.sp)
        self.assertEqual(st, 403)
        self.assertEqual(self.admit(a, token=self.h)[0], 403)

    def test_lease_token_is_required_to_complete_and_only_once(self):
        _, a = self.issued()
        _, adm = self.admit(a)
        aid = adm["id"]
        self.assertEqual(self.q("/execution-admission/%d/complete" % aid, {"lease_token": "wrong",
                                                                           "outcome": "succeeded"}, self.sp)[0], 400)
        st, done = self.q("/execution-admission/%d/complete" % aid,
                          {"lease_token": adm["lease_token"], "outcome": "succeeded"}, self.sp)
        self.assertEqual(st, 200)
        self.assertEqual(done["state"], "completed")
        self.assertEqual(done["outcome"], "succeeded")
        self.assertEqual(self.q("/execution-admission/%d/complete" % aid,
                                {"lease_token": adm["lease_token"], "outcome": "failed"}, self.sp)[0], 400)

    def test_expired_lease_cannot_complete_and_reclaim_fences_the_old_worker(self):
        _, a = self.issued()
        _, adm = self.admit(a)
        aid = adm["id"]
        self.s.db.execute("UPDATE execution_admissions SET lease_expires=? WHERE id=?", (time.time() - 1, aid))
        self.s.db.commit()
        self.assertEqual(self.q("/execution-admission/%d/complete" % aid,
                                {"lease_token": adm["lease_token"], "outcome": "succeeded"}, self.sp)[0], 400)
        st, sw = self.q("/execution-admission/sweep", {}, self.sp)
        self.assertEqual(st, 200)
        self.assertGreaterEqual(sw["expired"], 1)
        st, rec = self.q("/execution-admission/%d/reclaim" % aid, {}, self.sp)
        self.assertEqual(st, 200)
        self.assertEqual(rec["lease_epoch"], 2)
        self.assertNotEqual(rec["lease_token"], adm["lease_token"])
        # the old worker's token is fenced out
        self.assertEqual(self.q("/execution-admission/%d/complete" % aid,
                                {"lease_token": adm["lease_token"], "outcome": "succeeded"}, self.sp)[0], 400)
        st, done = self.q("/execution-admission/%d/complete" % aid,
                          {"lease_token": rec["lease_token"], "outcome": "succeeded"}, self.sp)
        self.assertEqual(st, 200)
        self.assertEqual(done["state"], "completed")

    def test_cancel_blocks_completion_and_reclaim(self):
        _, a = self.issued()
        _, adm = self.admit(a)
        aid = adm["id"]
        st, c = self.q("/execution-admission/%d/cancel" % aid, {}, self.sp)
        self.assertEqual(st, 200)
        self.assertEqual(c["state"], "cancelled")
        self.assertEqual(self.q("/execution-admission/%d/complete" % aid,
                                {"lease_token": adm["lease_token"], "outcome": "succeeded"}, self.sp)[0], 400)
        self.assertEqual(self.q("/execution-admission/%d/reclaim" % aid, {}, self.sp)[0], 400)

    def test_staging_binds_the_exact_catalog_bytes(self):
        import workloads
        _, a = self.issued()
        _, adm = self.admit(a)
        st, s = self.q("/execution-admission/%d/staging" % adm["id"], t=self.sp)
        self.assertEqual(st, 200)
        w = workloads.workload("idor-invoice")
        self.assertEqual(s["workload_id"], "idor-invoice")
        self.assertEqual(s["source_digest"], w["source_digest"])
        self.assertEqual(s["files"], w["files"])
        self.assertEqual(s["network"], "deny")
        self.assertTrue(s["execution_policy"])
        self.assertEqual(self.q("/execution-admission/%d/staging" % adm["id"])[0], 401)

    def test_revoking_the_approval_stops_the_lease(self):
        _, a = self.issued()
        _, adm = self.admit(a)
        aid = adm["id"]
        st, _ = self.q("/execution-authorization/revoke", {"id": a["id"]}, self.sp)
        self.assertEqual(st, 200)
        st, err = self.q("/execution-admission/%d/complete" % aid,
                         {"lease_token": adm["lease_token"], "outcome": "succeeded"}, self.sp)
        self.assertEqual(st, 400)
        self.assertIn("revoked", err["error"])
        self.assertEqual(self.q("/execution-admission/%d" % aid, t=self.sp)[1]["state"], "revoked")
        # a revoked admission cannot be reclaimed either
        self.assertEqual(self.q("/execution-admission/%d/reclaim" % aid, {}, self.sp)[0], 400)

    def test_expired_approval_blocks_renew_and_complete(self):
        from unittest.mock import patch
        _, a = self.issued()
        _, adm = self.admit(a)
        aid = adm["id"]
        expiry = a["receipt"]["payload"]["expires_at"]
        # Emulate the old code's overlong lease; the signed approval must still win.
        self.s.db.execute("UPDATE execution_admissions SET lease_expires=? WHERE id=?", (expiry + 120, aid))
        self.s.db.commit()
        with patch("time.time", return_value=expiry + 1):
            self.assertEqual(self.q("/execution-admission/%d/renew" % aid,
                                    {"lease_token": adm["lease_token"]}, self.sp)[0], 400)
            self.assertEqual(self.q("/execution-admission/%d/complete" % aid,
                                    {"lease_token": adm["lease_token"], "outcome": "succeeded"}, self.sp)[0], 400)
        self.assertEqual(self.q("/execution-admission/%d" % aid, t=self.sp)[1]["state"], "revoked")

    def test_duplicate_key_cannot_return_another_approvals_lease(self):
        _, a = self.issued()
        self.assertEqual(self.admit(a)[0], 201)
        self.clock += 30
        _, b = self.issued()
        status, rejected = self.admit(b)
        self.assertEqual(status, 400, rejected)
        self.assertNotIn("lease_token", rejected)
        self.assertEqual(self.admit(b, key="distinct")[0], 201)

    def test_terminal_admission_replay_does_not_return_token(self):
        _, a = self.issued()
        _, adm = self.admit(a)
        self.assertEqual(self.q("/execution-admission/%d/cancel" % adm["id"], {}, self.sp)[0], 200)
        status, rejected = self.admit(a)
        self.assertEqual(status, 400, rejected)
        self.assertNotIn("lease_token", rejected)

    def test_revoked_approval_cannot_reclaim_expired_lease(self):
        _, a = self.issued()
        _, adm = self.admit(a)
        aid = adm["id"]
        self.s.db.execute("UPDATE execution_admissions SET lease_expires=? WHERE id=?", (time.time()-1, aid))
        self.s.db.commit()
        self.assertEqual(self.q("/execution-authorization/revoke", {"id": a["id"]}, self.sp)[0], 200)
        self.assertEqual(self.q("/execution-admission/%d/reclaim" % aid, {}, self.sp)[0], 400)
        self.assertEqual(self.q("/execution-admission/%d/staging" % aid, t=self.sp)[0], 400)

    def test_renewal_and_reclaim_cannot_extend_beyond_signed_expiry(self):
        from unittest.mock import patch
        _, a = self.issued()
        _, adm = self.admit(a)
        aid = adm["id"]
        expiry = a["receipt"]["payload"]["expires_at"]
        self.s.db.execute("UPDATE execution_admissions SET lease_expires=? WHERE id=?", (expiry - 1, aid))
        self.s.db.commit()
        with patch("time.time", return_value=expiry - 2):
            st, renewed = self.q("/execution-admission/%d/renew" % aid,
                                 {"lease_token": adm["lease_token"]}, self.sp)
            self.assertEqual(st, 200, renewed)
            self.assertLessEqual(renewed["lease_expires"], expiry)
        self.s.db.execute("UPDATE execution_admissions SET lease_expires=? WHERE id=?", (expiry - 3, aid))
        self.s.db.commit()
        with patch("time.time", return_value=expiry - 2):
            st, reclaimed = self.q("/execution-admission/%d/reclaim" % aid, {}, self.sp)
            self.assertEqual(st, 200, reclaimed)
            self.assertLessEqual(reclaimed["lease_expires"], expiry)

    def test_changed_runtime_pin_denies_renewal_and_completion(self):
        from unittest.mock import patch
        _, a = self.issued()
        _, adm = self.admit(a)
        aid = adm["id"]
        with patch.dict("os.environ", {"BUGYTHON_SANDBOX_PROJECT": "bugython-other"}):
            self.assertEqual(self.q("/execution-admission/%d/renew" % aid,
                                    {"lease_token": adm["lease_token"]}, self.sp)[0], 403)
            self.assertEqual(self.q("/execution-admission/%d/complete" % aid,
                                    {"lease_token": adm["lease_token"], "outcome": "succeeded"}, self.sp)[0], 403)

    def test_concurrent_admits_consume_the_approval_once(self):
        import threading
        import app
        import execution_admission as ad
        _, a = self.issued()
        user = self.s.user_for_token(self.sp)
        self.s.db.commit()
        # Separate physical connections on both SQLite and PostgreSQL, not
        # conflicting transaction scopes on a single shared connection.
        stores = [app.Store(self.path) for _ in range(4)]
        for st in stores:
            ad._ready(st)
        gate = threading.Barrier(len(stores))
        granted, denied, unexpected = [], [], []

        def worker(i, st):
            gate.wait(timeout=10)
            try:
                code, _ = ad.admit(st, user, {"approval_id": a["id"],
                                              "receipt_sha256": a["receipt"]["sha256"],
                                              "idempotency_key": "race-%d" % i})
                granted.append(code)
            except ValueError as exc:
                denied.append(str(exc))
            except Exception as exc:
                unexpected.append(repr(exc))
            finally:
                st.db.close()

        ts = [threading.Thread(target=worker, args=(i, st)) for i, st in enumerate(stores)]
        for t in ts:
            t.start()
        for t in ts:
            t.join(timeout=15)
        self.assertFalse(any(t.is_alive() for t in ts))
        n = self.s.db.execute("SELECT COUNT(*) FROM execution_admissions WHERE approval_id=?",
                              (a["id"],)).fetchone()[0]
        self.assertEqual(n, 1)
        self.assertEqual(granted, [201])
        self.assertEqual(len(denied), 3)
        self.assertTrue(all("already been admitted" in msg for msg in denied), denied)
        self.assertEqual(unexpected, [])

    def test_tenant_isolation_and_listing(self):
        _, a = self.issued()
        _, adm = self.admit(a)
        self.s.create_user("other@x.io", "pw123456", "sponsor")
        other = self.s.login("other@x.io", "pw123456")
        self.assertEqual(self.q("/execution-admission/%d" % adm["id"], t=other)[0], 400)
        self.assertEqual(self.q("/execution-admission/%d/renew" % adm["id"],
                                {"lease_token": adm["lease_token"]}, other)[0], 400)
        self.assertEqual(self.q("/execution-admission", t=other)[1]["admissions"], [])
        mine = self.q("/execution-admission", t=self.sp)[1]["admissions"]
        self.assertEqual(len(mine), 1)
        # and execution is still disabled everywhere
        self.assertEqual(self.q("/exec/jobs", {"approval": a["receipt"]}, self.sp)[0], 403)


for _n in [n for n in dir(preflight.Authorization) if n.startswith("test_")]:
    setattr(Admission, _n, None)
