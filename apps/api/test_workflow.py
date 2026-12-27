import app, test_security as base

class Workflow(base.Sec):
    def test_full_lifecycle_and_rejections(self):
        self.report(); self.decide()
        post=lambda p,t,**b:self.q(p,dict(submission_id=1,**b),t)
        self.assertEqual(post("/retest",self.j,passed=True)[0],400)           # no fix yet
        self.assertEqual(post("/fix",self.h,commit="abc1234")[0],403)         # researcher cannot
        self.assertEqual(post("/fix",self.sp,commit="not-a-hash")[0],400)
        self.assertEqual(post("/fix",self.sp,commit="abc1234")[0],201)
        self.assertEqual(post("/retest",self.j,passed=False)[0],201)
        self.assertEqual(post("/fix",self.sp,commit="def5678")[0],201)
        self.assertEqual(post("/retest",self.j,passed=True)[0],201)
        self.assertEqual(post("/fix",self.sp,commit="abc9999")[0],400)        # already passed
        cred=post("/credential",self.h)[1]
        self.assertEqual(post("/credential",self.h)[1],cred)
        self.assertTrue(app.verify_receipt(cred)); self.assertNotIn("sp@x.io",str(cred))
        ev=self.s.export("sp@x.io")["events"]
        self.assertTrue(app.verify_events(ev,None,len(ev),ev[-1]["sha256"]))

for _name in [n for n in dir(base.Sec) if n.startswith("test_")]: setattr(Workflow,_name,None)  # don't rerun inherited tests
