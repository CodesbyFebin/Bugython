"""AgentGit local bare Git repository and reviewed merge tests."""
import os,tempfile,shutil,subprocess,sys
import test_security as base
import agentgit

class AgentGitTests(base.Sec):
 def setUp(self):
  super().setUp()
  self.old_root=agentgit.ROOT
  agentgit.ROOT=tempfile.mkdtemp(prefix="bugython-agentgit-test-")
 def tearDown(self):
  super().tearDown()
  shutil.rmtree(agentgit.ROOT,ignore_errors=True)
  agentgit.ROOT=self.old_root
 def test_create_branch_commit_and_pull_request(self):
  st,r=self.q("/agentgit/repos",{"name":"demo-repo","description":"Git integration test"},self.h)
  self.assertEqual(st,201); rid=r["id"]
  self.assertEqual(self.q("/agentgit/repos/"+rid+"/files",{"branch":"main","path":"bad.txt","content":"direct push"},self.h)[0],403)
  st,b=self.q("/agentgit/repos/"+rid+"/branches",t=self.h)
  self.assertEqual(st,200);self.assertIn("main",b["branches"])
  st,br=self.q("/agentgit/repos/"+rid+"/branches",{"name":"feature-test","from":"main"},self.h)
  self.assertEqual(st,201)
  st,commit=self.q("/agentgit/repos/"+rid+"/files",{"branch":"feature-test","path":"src/hello.txt","content":"hello from real git\n","message":"Add hello file"},self.h)
  self.assertEqual(st,201);self.assertEqual(len(commit["commit"]),40)
  st,filedata=self.q("/agentgit/repos/"+rid+"/file/feature-test/src/hello.txt",t=self.h)
  self.assertEqual(st,200);self.assertEqual(filedata["content"],"hello from real git\n")
  st,log=self.q("/agentgit/repos/"+rid+"/commits?branch=feature-test",None,self.h)
  self.assertEqual(st,200);self.assertTrue(any(x["sha"]==commit["commit"] for x in log["commits"]))
  st,p=self.q("/agentgit/repos/"+rid+"/pulls",{"title":"Add hello","source_branch":"feature-test","target_branch":"main"},self.h)
  self.assertEqual(st,201)
 def test_reject_path_traversal_and_unsafe_branch(self):
  _,r=self.q("/agentgit/repos",{"name":"safe-repo"},self.h);rid=r["id"]
  self.q("/agentgit/repos/"+rid+"/branches",{"name":"feature-safe","from":"main"},self.h)
  self.assertEqual(self.q("/agentgit/repos/"+rid+"/files",{"branch":"feature-safe","path":"../escape","content":"bad"},self.h)[0],400)
  self.assertEqual(self.q("/agentgit/repos/"+rid+"/branches",{"name":"../../oops","from":"main"},self.h)[0],400)
 def test_tenant_isolation_and_owner_permission(self):
  _,r=self.q("/agentgit/repos",{"name":"private-repo"},self.h);rid=r["id"]
  self.s.create_user("other@outside.test",base.PW,"sponsor")
  other=self.s.login("other@outside.test",base.PW)
  self.assertEqual(self.q("/agentgit/repos/"+rid+"/branches",t=other)[0],400)
  self.assertEqual(self.q("/agentgit/repos/"+rid+"/files",{"branch":"main","path":"x.txt","content":"x"},other)[0],400)
  self.assertEqual(self.q("/agentgit/repos",t=self.h)[0],200)
 def test_reviewed_pull_request_merges_real_git_refs(self):
  _,r=self.q("/agentgit/repos",{"name":"merge-repo"},self.h);rid=r["id"]
  self.q("/agentgit/repos/"+rid+"/branches",{"name":"feature-merge","from":"main"},self.h)
  self.q("/agentgit/repos/"+rid+"/files",{"branch":"feature-merge","path":"merged.txt","content":"merged\n"},self.h)
  _,p=self.q("/agentgit/repos/"+rid+"/pulls",{"title":"Merge feature","source_branch":"feature-merge","target_branch":"main"},self.h)
  hunter=self.s.user_for_token(self.h)
  self.s.create_user("reviewer@x.io",base.PW,"hunter",hunter["tenant"])
  reviewer=self.s.login("reviewer@x.io",base.PW)
  self.q("/agentgit/repos/"+rid+"/members",{"email":"reviewer@x.io","role":"reviewer"},self.h)
  st,_=self.q("/agentgit/repos/"+rid+"/pulls/"+p["id"]+"/review",{"decision":"approved","comment":"reviewed"},reviewer)
  self.assertEqual(st,201)
  st,out=self.q("/agentgit/repos/"+rid+"/pulls/"+p["id"]+"/merge",{"strategy":"merge"},self.h)
  self.assertEqual(st,200);self.assertEqual(out["state"],"merged")
  _,log=self.q("/agentgit/repos/"+rid+"/commits",None,self.h)
  self.assertTrue(any(x["sha"]==out["commit"] for x in log["commits"]))

 def test_pull_request_author_cannot_approve_own_change(self):
  _,r=self.q("/agentgit/repos",{"name":"review-repo"},self.h);rid=r["id"]
  self.q("/agentgit/repos/"+rid+"/branches",{"name":"feature-review","from":"main"},self.h)
  self.q("/agentgit/repos/"+rid+"/files",{"branch":"feature-review","path":"x.txt","content":"x"},self.h)
  _,p=self.q("/agentgit/repos/"+rid+"/pulls",{"title":"Review","source_branch":"feature-review","target_branch":"main"},self.h)
  self.assertEqual(self.q("/agentgit/repos/"+rid+"/pulls/"+p["id"]+"/review",{"decision":"approved"},self.h)[0],403)

 def test_pull_request_review_is_bound_to_exact_branch_heads(self):
  _,r=self.q("/agentgit/repos",{"name":"stale-review-repo"},self.h);rid=r["id"]
  self.q("/agentgit/repos/"+rid+"/branches",{"name":"feature-pinned","from":"main"},self.h)
  self.q("/agentgit/repos/"+rid+"/files",{"branch":"feature-pinned","path":"a.txt","content":"first\n"},self.h)
  _,p=self.q("/agentgit/repos/"+rid+"/pulls",{"title":"Pinned review","source_branch":"feature-pinned","target_branch":"main"},self.h)
  owner=self.s.user_for_token(self.h)
  self.s.create_user("review-pinned@x.io",base.PW,"hunter",owner["tenant"])
  reviewer=self.s.login("review-pinned@x.io",base.PW)
  self.q("/agentgit/repos/"+rid+"/members",{"email":"review-pinned@x.io","role":"reviewer"},self.h)
  self.q("/agentgit/repos/"+rid+"/files",{"branch":"feature-pinned","path":"b.txt","content":"changed after PR\n"},self.h)
  st,_=self.q("/agentgit/repos/"+rid+"/pulls/"+p["id"]+"/review",{"decision":"approved","comment":"must not approve stale head"},reviewer)
  self.assertEqual(st,400)
  st,refreshed=self.q("/agentgit/repos/"+rid+"/pulls/"+p["id"]+"/refresh",{},self.h)
  self.assertEqual(st,200);self.assertTrue(refreshed["reviews_cleared"])
  st,_=self.q("/agentgit/repos/"+rid+"/pulls/"+p["id"]+"/review",{"decision":"approved","comment":"review exact snapshot"},reviewer)
  self.assertEqual(st,201)
  self.q("/agentgit/repos/"+rid+"/files",{"branch":"feature-pinned","path":"c.txt","content":"changed after approval\n"},self.h)
  st,_=self.q("/agentgit/repos/"+rid+"/pulls/"+p["id"]+"/merge",{"strategy":"merge"},self.h)
  self.assertEqual(st,400)

 def test_repository_membership_is_required_and_roles_are_enforced(self):
  _,repo=self.q("/agentgit/repos",{"name":"rbac-repo"},self.h);rid=repo["id"]
  owner=self.s.user_for_token(self.h)
  self.s.create_user("repo-reader@x.io",base.PW,"hunter",owner["tenant"])
  reader=self.s.login("repo-reader@x.io",base.PW)
  reader_user_id=self.s.user_for_token(reader)["id"]
  self.assertEqual(self.q("/agentgit/repos",t=reader)[1]["repositories"],[])
  self.assertEqual(self.q("/agentgit/repos/"+rid+"/branches",t=reader)[0],403)
  st,added=self.q("/agentgit/repos/"+rid+"/members",{"email":"repo-reader@x.io","role":"reader"},self.h)
  self.assertEqual(st,201);self.assertEqual(added["role"],"reader")
  self.assertEqual(self.q("/agentgit/repos",t=reader)[1]["repositories"][0]["id"],rid)
  self.assertEqual(self.q("/agentgit/repos/"+rid+"/branches",t=reader)[0],200)
  self.assertEqual(self.q("/agentgit/repos/"+rid+"/branches",{"name":"reader-branch","from":"main"},reader)[0],403)
  self.q("/agentgit/repos/"+rid+"/branches",{"name":"review-feature","from":"main"},self.h)
  self.q("/agentgit/repos/"+rid+"/files",{"branch":"review-feature","path":"review.txt","content":"review me"},self.h)
  _,pull=self.q("/agentgit/repos/"+rid+"/pulls",{"title":"Role-gated review","source_branch":"review-feature","target_branch":"main"},self.h)
  self.assertEqual(self.q("/agentgit/repos/"+rid+"/pulls/"+pull["id"]+"/review",{"decision":"approved","comment":"reader cannot review"},reader)[0],403)
  st,updated=self.q("/agentgit/repos/"+rid+"/members",{"email":"repo-reader@x.io","role":"reviewer"},self.h)
  self.assertEqual(st,201)
  self.assertEqual(self.q("/agentgit/repos/"+rid+"/pulls/"+pull["id"]+"/review",{"decision":"approved","comment":"reviewer can review"},reader)[0],201)
  st,updated=self.q("/agentgit/repos/"+rid+"/members",{"email":"repo-reader@x.io","role":"writer"},self.h)
  self.assertEqual(st,201);self.assertEqual(updated["role"],"writer")
  self.assertEqual(self.q("/agentgit/repos/"+rid+"/branches",{"name":"writer-branch","from":"main"},reader)[0],201)
  st,removed=self.q("/agentgit/repos/"+rid+"/members/"+str(reader_user_id)+"/remove",{},self.h)
  self.assertEqual(st,200)
  self.assertEqual(self.q("/agentgit/repos/"+rid+"/branches",t=reader)[0],403)
  self.s.create_user("other-tenant@x.io",base.PW,"sponsor")
  other=self.s.login("other-tenant@x.io",base.PW)
  self.assertEqual(self.q("/agentgit/repos/"+rid+"/branches",t=other)[0],400)

 def test_git_volume_backup_restore_recovers_refs_and_objects(self):
  _,repo=self.q("/agentgit/repos",{"name":"recovery-repo"},self.h);rid=repo["id"]
  self.q("/agentgit/repos/"+rid+"/branches",{"name":"feature-recovery","from":"main"},self.h)
  _,commit=self.q("/agentgit/repos/"+rid+"/files",{"branch":"feature-recovery","path":"proof/recovery.txt","content":"persistent Git volume recovery\n","message":"Add recovery proof"},self.h)
  row=self.s.db.execute("SELECT path FROM ag_repos WHERE id=?",(rid,)).fetchone()
  git_path=row["path"]
  self.assertTrue(os.path.isdir(git_path))
  root=agentgit.ROOT
  archive=os.path.join(tempfile.gettempdir(),"bugython-git-recovery-"+rid+".tar.gz")
  script=os.path.abspath(os.path.join(os.path.dirname(__file__),"..","..","scripts","git_storage_backup.py"))
  try:
   subprocess.run([sys.executable,script,"backup","--root",root,"--out",archive],check=True,capture_output=True,text=True)
   subprocess.run([sys.executable,script,"verify","--archive",archive],check=True,capture_output=True,text=True)
   shutil.rmtree(root)
   subprocess.run([sys.executable,script,"restore","--archive",archive,"--root",root],check=True,capture_output=True,text=True)
   agentgit._ag_ready=False
   st,branches=self.q("/agentgit/repos/"+rid+"/branches",t=self.h)
   self.assertEqual(st,200);self.assertIn("feature-recovery",branches["branches"])
   st,content=self.q("/agentgit/repos/"+rid+"/file/feature-recovery/proof/recovery.txt",t=self.h)
   self.assertEqual(st,200);self.assertEqual(content["content"],"persistent Git volume recovery\n")
   st,log=self.q("/agentgit/repos/"+rid+"/commits?branch=feature-recovery",None,self.h)
   self.assertEqual(st,200);self.assertTrue(any(x["sha"]==commit["commit"] for x in log["commits"]))
   self.assertEqual(subprocess.run(["git","--git-dir",git_path,"fsck","--full"],capture_output=True).returncode,0)
   refused=subprocess.run([sys.executable,script,"restore","--archive",archive,"--root",root],capture_output=True,text=True)
   self.assertNotEqual(refused.returncode,0)
  finally:
   if os.path.exists(archive):os.unlink(archive)

 def test_repository_bundle_exports_a_real_git_bundle(self):
  _,r=self.q("/agentgit/repos",{"name":"bundle-repo"},self.h);rid=r["id"]
  st,out=self.q("/agentgit/repos/"+rid+"/bundle",t=self.h)
  self.assertEqual(st,200)
  import base64
  raw=base64.b64decode(out["base64"])
  self.assertGreater(len(raw),20)
  self.assertTrue(raw.startswith(b"# v2 git bundle") or raw.startswith(b"# v3 git bundle"))
  self.assertEqual(out["filename"],"bundle-repo.bundle")

 def test_agentgit_event_chain_verification_detects_tampering(self):
  _,r=self.q("/agentgit/repos",{"name":"event-verify-repo"},self.h);rid=r["id"]
  st,ok=self.q("/agentgit/repos/"+rid+"/events/verify",t=self.h)
  self.assertEqual(st,200);self.assertTrue(ok["valid"]);self.assertEqual(ok["count"],1)
  with self.s.db:
   self.s.db.execute("UPDATE ag_events SET detail='tampered' WHERE repo_id=? AND seq=1",(rid,))
  st,bad=self.q("/agentgit/repos/"+rid+"/events/verify",t=self.h)
  self.assertEqual(st,200);self.assertFalse(bad["valid"])
  self.assertTrue(any("digest mismatch" in p for p in bad["problems"]))

for _n in [n for n in dir(base.Sec) if n.startswith("test_")]:
 setattr(AgentGitTests,_n,None)
