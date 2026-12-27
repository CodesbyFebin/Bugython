"""AgentGit local bare Git repository and reviewed merge tests."""
import os,tempfile,shutil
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
  self.assertEqual(st,200);self.assertEqual(filedata["content"],"hello from real git\\n")
  st,log=self.q("/agentgit/repos/"+rid+"/commits",t=self.h)
  self.assertEqual(st,200);self.assertTrue(any(x["sha"]==commit["commit"] for x in log["commits"]))
  st,p=self.q("/agentgit/repos/"+rid+"/pulls",{"title":"Add hello","source_branch":"feature-test","target_branch":"main"},self.h)
  self.assertEqual(st,201)
 def test_reject_path_traversal_and_unsafe_branch(self):
  _,r=self.q("/agentgit/repos",{"name":"safe-repo"},self.h);rid=r["id"]
  self.assertEqual(self.q("/agentgit/repos/"+rid+"/files",{"branch":"main","path":"../escape","content":"bad"},self.h)[0],400)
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
  st,_=self.q("/agentgit/repos/"+rid+"/pulls/"+p["id"]+"/review",{"decision":"approved","comment":"reviewed"},reviewer)
  self.assertEqual(st,201)
  st,out=self.q("/agentgit/repos/"+rid+"/pulls/"+p["id"]+"/merge",{"strategy":"merge"},self.h)
  self.assertEqual(st,200);self.assertEqual(out["state"],"merged")
  _,log=self.q("/agentgit/repos/"+rid+"/commits",{"branch":"main"},self.h)
  self.assertTrue(any(x["sha"]==out["commit"] for x in log["commits"]))

 def test_pull_request_author_cannot_approve_own_change(self):
  _,r=self.q("/agentgit/repos",{"name":"review-repo"},self.h);rid=r["id"]
  self.q("/agentgit/repos/"+rid+"/branches",{"name":"feature-review","from":"main"},self.h)
  self.q("/agentgit/repos/"+rid+"/files",{"branch":"feature-review","path":"x.txt","content":"x"},self.h)
  _,p=self.q("/agentgit/repos/"+rid+"/pulls",{"title":"Review","source_branch":"feature-review","target_branch":"main"},self.h)
  self.assertEqual(self.q("/agentgit/repos/"+rid+"/pulls/"+p["id"]+"/review",{"decision":"approved"},self.h)[0],403)

for _n in [n for n in dir(base.Sec) if n.startswith("test_")]:
 setattr(AgentGitTests,_n,None)
