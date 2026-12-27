"""HTTP regression tests for the RC14/RC22 reconciliation, no workload execution."""
from unittest.mock import patch
import hacksandbox
import test_security as base


class Boundary(base.Sec):
    def test_legacy_remote_mutations_rejected_even_with_operator_token(self):
        with patch.dict("os.environ", {"BUGYTHON_HSX_TOKEN": "o"*40,
                                      "BUGYTHON_HSX_URL": "http://127.0.0.1:1"}):
            for path in ("/exec/jobs", "/exec/jobs/1/cancel", "/exec/jobs/1/approve",
                         "/exec/jobs/1/export", "/exec/jobs/1/anything", "/exec/submit"):
                for token in (self.sp, self.j):
                    status, result = self.q(path, {"challenge_id": "A", "repository": "fixture/education",
                                                  "commit": "a"*40}, token)
                    self.assertEqual(status, 403)
                    self.assertIs(result["executionEnabled"], False)
                self.assertEqual(self.q(path, {}, None)[0], 401)

    def test_scoped_read_only_status_is_reachable_through_http(self):
        with patch.dict("os.environ", {"BUGYTHON_SANDBOX_TENANT": "sp@x.io",
                                       "BUGYTHON_SANDBOX_PROJECT": "bugython-fixture",
                                       "BUGYTHON_SANDBOX_TOKEN": "r"*40,
                                       "BUGYTHON_SANDBOX_ORIGIN": "http://127.0.0.1:1",
                                       "BUGYTHON_SANDBOX_PUBLIC_KEY": "/nonexistent/rc23.pem"}):
            for path in ("/execution-center", "/exec/runtime"):
                self.assertEqual(self.q(path)[0], 401)
                self.assertEqual(self.q(path, t=self.h)[0], 403)
                status, result = self.q(path, t=self.sp)
                self.assertEqual(status, 503)
                self.assertIs(result["executionEnabled"], False)

    def test_historical_rows_are_preserved_but_not_trusted(self):
        hacksandbox._ready(self.s)
        with self.s.db:
            self.s.db.execute("INSERT INTO hsx_jobs(id,task_id,tenant,challenge_id,capabilities,verified)"
                              " VALUES(?,?,?,?,?,?)", (1,"historical","sp@x.io","A","[]",1))
        self.s.create_user("other@x.io", base.PW, "sponsor")
        self.s.create_user("admin@x.io", base.PW, "admin")
        for email in ("other@x.io", "admin@x.io"):
            token = self.s.login(email, base.PW)
            self.assertEqual(self.q("/exec/jobs", t=token)[1]["jobs"], [])
            self.assertEqual(self.q("/exec/jobs/1", t=token)[0], 400)
        status, result = self.q("/exec/jobs/1", t=self.sp)
        self.assertEqual(status, 200)
        self.assertTrue(result["historical_verified"])
        self.assertFalse(result["verified"])
        self.assertEqual(self.s.db.execute("SELECT verified FROM hsx_jobs WHERE id=1").fetchone()[0], 1)
        self.assertFalse(self.q("/exec/jobs/1/verify", {}, self.j)[1]["verified"])
        self.assertEqual(self.q("/exec/jobs", t=self.h)[0], 403)


for name in [n for n in dir(base.Sec) if n.startswith("test_")]:
    setattr(Boundary, name, None)
