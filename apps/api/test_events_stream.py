"""I09 — event-chain verification must not need the whole chain in memory."""
import tracemalloc
import unittest

import app
import test_security as base


class Stream(unittest.TestCase):
    def setUp(self):
        import os, tempfile
        self.d = tempfile.mkdtemp()
        app.KEY_PATH = os.path.join(self.d, "k")
        self.s = s = app.Store(os.path.join(self.d, "db"))
        s.create_user("sp@x.io", "pw123456", "sponsor")
        sp = s.user_for_token(s.login("sp@x.io", "pw123456"))
        s.create_challenge(sp, "C0", "t", "Web", "lab.test", 100)
        s.approve("C0")
        with s.db:                                   # extend the chain with 300 signed events
            for i in range(300):
                s.emit("sp@x.io", {"type": "authorization", "challenge": "C%d" % (i + 1), "note": "x" * 200})
        self.count, self.head = s.event_head("sp@x.io")

    def test_iter_and_list_verifiers_agree(self):
        ev = self.s.export("sp@x.io")["events"]
        self.assertEqual(len(ev), self.count)
        self.assertTrue(app.verify_events(ev, None, self.count, self.head))
        self.assertTrue(app.verify_events_iter(iter(ev), None, self.count, self.head))
        self.assertTrue(app.verify_events_iter(self.s.iter_events("sp@x.io"), None, self.count, self.head))

    def test_iter_verifier_rejects_tamper_and_wrong_head(self):
        ev = self.s.export("sp@x.io")["events"]
        bad = [dict(r) for r in ev]
        bad[5] = dict(bad[5], payload=dict(bad[5]["payload"], challenge="tampered"))
        self.assertFalse(app.verify_events_iter(iter(bad), None, self.count, self.head))
        self.assertFalse(app.verify_events_iter(self.s.iter_events("sp@x.io"), None, self.count, "0" * 64))
        self.assertFalse(app.verify_events_iter(self.s.iter_events("sp@x.io"), None, self.count - 1, self.head))

    def test_streaming_uses_less_memory_than_materialising(self):
        tracemalloc.start()
        ev = self.s.export("sp@x.io")["events"]
        peak_list = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        del ev
        tracemalloc.start()
        ok = app.verify_events_iter(self.s.iter_events("sp@x.io"), None, self.count, self.head)
        peak_stream = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        self.assertTrue(ok)
        self.assertLess(peak_stream, peak_list / 2,
                        "stream peak %d vs list peak %d" % (peak_stream, peak_list))


class EventsApi(base.Sec):
    def test_events_limit_returns_only_the_last_n(self):
        self.report("xss one"); self.decide(1, 50)
        full = self.q("/events", t=self.sp)[1]
        st, page = self.q("/events?limit=2", t=self.sp)
        self.assertEqual(st, 200)
        self.assertEqual(len(page["events"]), 2)
        self.assertEqual(page["count"], full["count"])
        self.assertEqual(page["head"], full["head"])
        self.assertEqual(page["events"][-1]["sha256"], full["events"][-1]["sha256"])
        # a page is a tail, not a whole chain: the last event must link to the one before it
        self.assertEqual(page["events"][-1]["payload"]["prev_event"], page["events"][0]["sha256"])
        self.assertFalse(app.verify_events_iter(iter(page["events"]), None, 2, page["events"][-1]["sha256"]))

    def test_events_limit_is_validated(self):
        self.assertEqual(self.q("/events?limit=0", t=self.sp)[0], 400)
        self.assertEqual(self.q("/events?limit=abc", t=self.sp)[0], 400)
        self.assertEqual(self.q("/events?limit=5000", t=self.sp)[0], 400)

    def test_events_without_limit_is_unchanged(self):
        self.report("xss one"); self.decide(1, 50)
        body = self.q("/events", t=self.sp)[1]
        self.assertEqual(len(body["events"]), body["count"])
        self.assertTrue(app.verify_events(body["events"], None, body["count"], body["head"]))


for _name in [n for n in dir(base.Sec) if n.startswith("test_")]:
    setattr(EventsApi, _name, None)
