"""Real, tenant-scoped local Git repositories and reviewed pull requests.

Git commands use argv (never a shell), server-generated repository paths, bounded
timeouts and validated relative file paths. This is a local Git service, not GitHub
hosting; external remotes are not configured by this module.
"""
import hashlib, json, os, re, shutil, subprocess, tempfile, time, uuid
import app
from urllib.parse import unquote

_db_path=os.environ.get("BUGYTHON_DB","")
_default_git_root=(os.path.join(os.path.dirname(os.path.abspath(_db_path)),"agentgit")
                   if _db_path and "://" not in _db_path
                   else os.path.join(os.path.dirname(os.path.abspath(__file__)),"git-data"))
ROOT=os.environ.get("BUGYTHON_GIT_ROOT",_default_git_root)

def enabled():
    return os.environ.get("BUGYTHON_LOCAL_GIT") == "1" and bool(shutil.which("git"))
SCHEMA="""
CREATE TABLE IF NOT EXISTS ag_repos(id TEXT PRIMARY KEY,tenant TEXT NOT NULL,name TEXT NOT NULL,description TEXT NOT NULL,owner_id INTEGER NOT NULL,path TEXT NOT NULL,default_branch TEXT NOT NULL,created DOUBLE PRECISION NOT NULL,UNIQUE(tenant,name));
CREATE TABLE IF NOT EXISTS ag_pulls(id TEXT PRIMARY KEY,repo_id TEXT NOT NULL,tenant TEXT NOT NULL,title TEXT NOT NULL,source_branch TEXT NOT NULL,target_branch TEXT NOT NULL,state TEXT NOT NULL,created_by INTEGER NOT NULL,created DOUBLE PRECISION NOT NULL,merged_commit TEXT,source_sha TEXT,target_sha TEXT);
CREATE TABLE IF NOT EXISTS ag_reviews(id INTEGER PRIMARY KEY,pull_id TEXT NOT NULL,tenant TEXT NOT NULL,reviewer_id INTEGER NOT NULL,decision TEXT NOT NULL,comment TEXT NOT NULL,created DOUBLE PRECISION NOT NULL);
CREATE TABLE IF NOT EXISTS ag_events(id INTEGER PRIMARY KEY,repo_id TEXT NOT NULL,tenant TEXT NOT NULL,seq INTEGER NOT NULL,prev_hash TEXT NOT NULL,hash TEXT NOT NULL,actor_id INTEGER NOT NULL,event TEXT NOT NULL,detail TEXT NOT NULL,created DOUBLE PRECISION NOT NULL,UNIQUE(repo_id,seq));
CREATE TABLE IF NOT EXISTS ag_members(repo_id TEXT NOT NULL,tenant TEXT NOT NULL,user_id INTEGER NOT NULL,role TEXT NOT NULL,created DOUBLE PRECISION NOT NULL,PRIMARY KEY(repo_id,user_id));
CREATE INDEX IF NOT EXISTS ag_members_user ON ag_members(tenant,user_id);
CREATE INDEX IF NOT EXISTS ag_repos_tenant ON ag_repos(tenant,created);
CREATE INDEX IF NOT EXISTS ag_pulls_repo ON ag_pulls(repo_id,created);
CREATE INDEX IF NOT EXISTS ag_events_repo ON ag_events(repo_id,seq);
"""
def _bundle(repo):
 fd,path=tempfile.mkstemp(prefix="bugython-export-",suffix=".bundle")
 os.close(fd)
 try:
  _git(["--git-dir",repo["path"],"bundle","create",path,"--all"],timeout=30)
  with open(path,"rb") as fh:
   raw=fh.read(20*1024*1024+1)
  if len(raw)>20*1024*1024:raise ValueError("Git bundle exceeds 20 MB export limit")
  import base64
  return 200,{"filename":repo["name"]+".bundle","content_type":"application/x-git-bundle","base64":base64.b64encode(raw).decode("ascii"),"bytes":len(raw),"provider":"local-git"}
 finally:
  try:os.unlink(path)
  except OSError:pass

def _events(store,user,repo):
 rows=store.db.execute("SELECT seq,prev_hash,hash,actor_id,event,detail,created FROM ag_events WHERE repo_id=? AND tenant=? ORDER BY seq DESC LIMIT 200",(repo["id"],user["tenant"])).fetchall()
 return 200,{"events":[dict(r) for r in rows]}

def _verify_events(store,user,repo):
 rows=store.db.execute("SELECT seq,prev_hash,hash,actor_id,event,detail FROM ag_events WHERE repo_id=? AND tenant=? ORDER BY seq",(repo["id"],user["tenant"])).fetchall()
 prev="GENESIS";problems=[]
 for expected,row in enumerate(rows,1):
  body={"repo_id":repo["id"],"seq":row["seq"],"prev":row["prev_hash"],"actor_id":row["actor_id"],"event":row["event"],"detail":row["detail"]}
  digest=hashlib.sha256(json.dumps(body,sort_keys=True,separators=(",",":")).encode()).hexdigest()
  if row["seq"]!=expected:problems.append("sequence mismatch at "+str(expected))
  if row["prev_hash"]!=prev:problems.append("previous hash mismatch at "+str(expected))
  if row["hash"]!=digest:problems.append("digest mismatch at "+str(expected))
  prev=row["hash"]
 return 200,{"valid":not problems,"count":len(rows),"head":prev if rows else "GENESIS","problems":problems[:20]}

def _clone(repo):
 d=tempfile.mkdtemp(prefix="bugython-git-")
 try:
  _git(["clone","--no-local","--no-recurse-submodules",repo["path"],d],timeout=30)
  return d
 except Exception:
  shutil.rmtree(d,ignore_errors=True);raise
def _cleanup(d):
 shutil.rmtree(d,ignore_errors=True)
def _event(store,user,rid,event,detail):
 if not getattr(store,"is_pg",False) and not store.db.in_transaction:
  store.db.execute("BEGIN IMMEDIATE")
 store.db.execute("SELECT id FROM ag_repos WHERE id=?"+store.fu(),(rid,)).fetchone()
 row=store.db.execute("SELECT seq,hash FROM ag_events WHERE repo_id=? ORDER BY seq DESC LIMIT 1",(rid,)).fetchone()
 seq=row["seq"]+1 if row else 1; prev=row["hash"] if row else "GENESIS"
 body={"repo_id":rid,"seq":seq,"prev":prev,"actor_id":user["id"],"event":event,"detail":detail}
 h=hashlib.sha256(json.dumps(body,sort_keys=True,separators=(",",":")).encode()).hexdigest()
 store.db.execute("INSERT INTO ag_events(repo_id,tenant,seq,prev_hash,hash,actor_id,event,detail,created) VALUES(?,?,?,?,?,?,?,?,?)",(rid,user["tenant"],seq,prev,h,user["id"],event,detail,time.time()))
 return {"seq":seq,"hash":h,"prev":prev,"event":event,"detail":detail}
def _safe_branch(s):
 s=str(s or "")
 if len(s)>120 or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*",s) or ".." in s or s.endswith("/") or "//" in s: raise ValueError("invalid branch name")
 return s
def _safe_path(s):
 s=str(s or "")
 if not s or len(s)>240 or s.startswith("/") or any(ord(c)<32 for c in s) or "\\" in s or ":" in s or any(x in ("",".","..") or x.casefold().rstrip(" .")==".git" or x.endswith((" ",".")) for x in s.split("/")): raise ValueError("invalid relative file path")
 return s
def _ensure(store):
 if getattr(store,"_ag_ready",False):return
 os.makedirs(ROOT,mode=0o700,exist_ok=True)
 os.makedirs(os.path.join(ROOT,"empty-template"),mode=0o700,exist_ok=True)
 if not getattr(store,"is_pg",False):
  store.db.executescript(SCHEMA)
  store.db.execute("INSERT OR IGNORE INTO ag_members(repo_id,tenant,user_id,role,created) SELECT id,tenant,owner_id,'owner',created FROM ag_repos")
  cols={r["name"] for r in store.db.execute("PRAGMA table_info(ag_pulls)").fetchall()}
  if "source_sha" not in cols: store.db.execute("ALTER TABLE ag_pulls ADD COLUMN source_sha TEXT")
  if "target_sha" not in cols: store.db.execute("ALTER TABLE ag_pulls ADD COLUMN target_sha TEXT")
  store.db.commit()
 store._ag_ready=True
def _git(args,cwd=None,timeout=20,strip=True):
 env={"PATH":os.environ.get("PATH","/usr/bin:/bin"),"HOME":os.environ.get("HOME","/tmp"),"GIT_TERMINAL_PROMPT":"0","GIT_CONFIG_NOSYSTEM":"1","GIT_CONFIG_GLOBAL":"/dev/null","GIT_TEMPLATE_DIR":os.path.join(ROOT,"empty-template"),"GIT_CONFIG_COUNT":"3","GIT_CONFIG_KEY_0":"core.hooksPath","GIT_CONFIG_VALUE_0":"/dev/null","GIT_CONFIG_KEY_1":"protocol.allow","GIT_CONFIG_VALUE_1":"never","GIT_CONFIG_KEY_2":"protocol.file.allow","GIT_CONFIG_VALUE_2":"always","GIT_LITERAL_PATHSPECS":"1"}
 p=subprocess.run([shutil.which("git") or "git"]+args,cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=timeout)
 if p.returncode: raise ValueError((p.stderr.strip() or "git command failed")[:1200])
 return p.stdout.strip() if strip else p.stdout
def _repo(store,user,rid,write=False):
 _ensure(store)
 r=store.db.execute("SELECT * FROM ag_repos WHERE id=? AND tenant=?",(rid,user["tenant"])).fetchone()
 if not r: raise ValueError("unknown repository")
 member=store.db.execute("SELECT role FROM ag_members WHERE repo_id=? AND tenant=? AND user_id=?",(rid,user["tenant"],user["id"])).fetchone()
 role="admin" if user["role"]=="admin" else "owner" if int(r["owner_id"])==int(user["id"]) else (member["role"] if member else None)
 if role is None: raise PermissionError("repository membership required")
 if write and role not in ("admin","owner","writer"): raise PermissionError("repository writer permission required")
 out=dict(r)
 expected=os.path.join(os.path.abspath(ROOT),hashlib.sha256(user["tenant"].encode()).hexdigest()[:24],rid+".git")
 if not re.fullmatch(r"[0-9a-f-]{36}",rid) or os.path.abspath(out["path"])!=expected or os.path.realpath(expected)!=expected or not os.path.isdir(expected):
  raise ValueError("repository storage unavailable; restore and verify the configured Git root")
 out["path"]=expected;out["member_role"]=role
 return out
def _list_repos(store,user):
 if user["role"]=="admin":
  rows=store.db.execute("SELECT id,name,description,owner_id,default_branch,created FROM ag_repos WHERE tenant=? ORDER BY created DESC",(user["tenant"],)).fetchall()
 else:
  rows=store.db.execute("SELECT r.id,r.name,r.description,r.owner_id,r.default_branch,r.created FROM ag_repos r LEFT JOIN ag_members m ON m.repo_id=r.id AND m.user_id=? WHERE r.tenant=? AND (r.owner_id=? OR m.user_id IS NOT NULL) ORDER BY r.created DESC",(user["id"],user["tenant"],user["id"])).fetchall()
 return 200,{"repositories":[dict(r) for r in rows],"provider":"local-git"}
def _create_repo(store,user,d):
 name=str(d.get("name") or "").strip()
 desc=str(d.get("description") or "").strip()
 if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}",name): raise ValueError("repository name must be 1-80 safe characters")
 if len(desc)>2000: raise ValueError("description too long")
 if store.db.execute("SELECT COUNT(*) FROM ag_repos WHERE tenant=?",(user["tenant"],)).fetchone()[0]>=20:raise ValueError("local repository count limit reached")
 if store.db.execute("SELECT 1 FROM ag_repos WHERE tenant=? AND name=?",(user["tenant"],name)).fetchone():raise ValueError("repository name already exists")
 rid=str(uuid.uuid4()); tenant=hashlib.sha256(user["tenant"].encode()).hexdigest()[:24]
 base=os.path.join(os.path.abspath(ROOT),tenant)
 if os.path.realpath(base)!=base:raise ValueError("repository root must not contain symlinks")
 os.makedirs(base,mode=0o700,exist_ok=True)
 path=os.path.join(base,rid+".git"); now=time.time()
 _git(["init","--bare","--object-format=sha1",path])
 with tempfile.TemporaryDirectory(prefix="bugython-init-") as work:
  _git(["clone",path,work])
  _git(["config","user.name","Bugython Workspace"],cwd=work)
  _git(["config","user.email","bugython@localhost"],cwd=work)
  with open(os.path.join(work,"README.md"),"w") as f:f.write("# "+name+"\n\n"+desc+"\n")
  _git(["add","README.md"],cwd=work);_git(["commit","-m","Initial repository"],cwd=work)
  _git(["branch","-M","main"],cwd=work);_git(["push","origin","main"],cwd=work)
  _git(["symbolic-ref","HEAD","refs/heads/main"],cwd=path)
 with store.db:
  store.db.execute("INSERT INTO ag_repos(id,tenant,name,description,owner_id,path,default_branch,created) VALUES(?,?,?,?,?,?,?,?)",(rid,user["tenant"],name,desc,user["id"],path,"main",now))
  store.db.execute("INSERT INTO ag_members(repo_id,tenant,user_id,role,created) VALUES(?,?,?,?,?)",(rid,user["tenant"],user["id"],"owner",now))
  _event(store,user,rid,"REPOSITORY_CREATED",name)
 return 201,{"id":rid,"name":name,"description":desc,"default_branch":"main","created":now,"provider":"local-git"}
def _branches(repo):
 return 200,{"branches":_git(["--git-dir",repo["path"],"for-each-ref","--format=%(refname:short)","refs/heads"]).splitlines()}
def _create_branch(store,user,repo,d):
 name=_safe_branch(d.get("name"));base=_safe_branch(d.get("from") or repo["default_branch"])
 _git(["--git-dir",repo["path"],"branch",name,base])
 with store.db:_event(store,user,repo["id"],"BRANCH_CREATED",name+" from "+base)
 return 201,{"name":name,"from":base}
def _tree(repo,branch):
 branch=_safe_branch(branch or repo["default_branch"])
 out=_git(["--git-dir",repo["path"],"ls-tree","-r","--name-only",branch])
 return 200,{"branch":branch,"files":out.splitlines() if out else []}
def _read_file(repo,branch,path):
 branch=_safe_branch(branch);path=_safe_path(path)
 out=_git(["--git-dir",repo["path"],"show",branch+":"+path],timeout=15,strip=False)
 if len(out.encode())>500000: raise ValueError("file exceeds 500 KB read limit")
 return 200,{"branch":branch,"path":path,"content":out}
def _pull_diff(store,user,repo,pid):
 pull=store.db.execute("SELECT * FROM ag_pulls WHERE id=? AND repo_id=? AND tenant=?",(pid,repo["id"],user["tenant"])).fetchone()
 if not pull:raise ValueError("unknown pull request")
 out=_git(["--git-dir",repo["path"],"diff","--no-ext-diff","--no-textconv","--no-color",pull["target_branch"]+"..."+pull["source_branch"],"--stat"])
 patch=_git(["--git-dir",repo["path"],"diff","--no-ext-diff","--no-textconv","--no-color",pull["target_branch"]+"..."+pull["source_branch"]],strip=False)
 return 200,{"stat":out[:12000],"patch":patch[:60000],"truncated":len(patch)>60000}
def _write_file(store,user,repo,d):
 branch=_safe_branch(d.get("branch") or repo["default_branch"])
 if branch==repo["default_branch"]:raise PermissionError("default branch is protected; create a feature branch and use a reviewed pull request")
 path=_safe_path(d.get("path"));content=d.get("content")
 if not isinstance(content,str) or len(content.encode())>500000: raise ValueError("file content must be text up to 500 KB")
 msg=str(d.get("message") or ("Update "+path))[:160]
 work=_clone(repo)
 try:
  _git(["checkout",branch],cwd=work)
  dest=os.path.realpath(os.path.join(work,path))
  if not dest.startswith(os.path.realpath(work)+os.sep):raise ValueError("invalid file path")
  os.makedirs(os.path.dirname(dest),exist_ok=True)
  with open(dest,"w",encoding="utf-8") as f:f.write(content)
  _git(["add","--",path],cwd=work)
  if not _git(["status","--porcelain"],cwd=work):return 200,{"changed":False,"branch":branch}
  _git(["config","user.name","Bugython Agent"],cwd=work);_git(["config","user.email","agent@localhost"],cwd=work)
  _git(["commit","-m",msg],cwd=work);sha=_git(["rev-parse","HEAD"],cwd=work)
  _git(["push","origin",branch],cwd=work)
  with store.db:_event(store,user,repo["id"],"COMMIT_CREATED",sha+" "+branch+" "+path)
  return 201,{"commit":sha,"branch":branch,"path":path}
 finally:_cleanup(work)
def _log(repo,branch):
 branch=_safe_branch(branch or repo["default_branch"])
 out=_git(["--git-dir",repo["path"],"log",branch,"-30","--format=%H%x09%an%x09%aI%x09%s"])
 return 200,{"commits":[{"sha":x.split("\t",3)[0],"author":x.split("\t",3)[1],"date":x.split("\t",3)[2],"message":x.split("\t",3)[3]} for x in out.splitlines() if len(x.split("\t",3))==4]}
def _list_members(store,user,repo):
 rows=store.db.execute("SELECT m.user_id,u.email,m.role,m.created FROM ag_members m JOIN users u ON u.id=m.user_id WHERE m.repo_id=? AND m.tenant=? ORDER BY m.created",(repo["id"],user["tenant"])).fetchall()
 return 200,{"members":[dict(r) for r in rows]}

def _add_member(store,user,repo,d):
 if user["role"]!="admin" and int(repo["owner_id"])!=int(user["id"]):raise PermissionError("repository owner permission required to manage members")
 email=str(d.get("email") or "").strip().lower()
 role=str(d.get("role") or "reader")
 if role not in ("reader","reviewer","writer"):raise ValueError("member role must be reader, reviewer or writer")
 target=store.db.execute("SELECT id,tenant FROM users WHERE lower(email)=?",(email,)).fetchone()
 if not target or target["tenant"]!=user["tenant"]:raise ValueError("member must be an existing user in the same tenant")
 if int(target["id"])==int(repo["owner_id"]):raise ValueError("repository owner already has owner access")
 now=time.time()
 with store.db:
  store.db.execute("INSERT INTO ag_members(repo_id,tenant,user_id,role,created) VALUES(?,?,?,?,?) ON CONFLICT(repo_id,user_id) DO UPDATE SET role=excluded.role",(repo["id"],user["tenant"],target["id"],role,now))
  _event(store,user,repo["id"],"REPOSITORY_MEMBER_"+role.upper(),email)
 return 201,{"user_id":target["id"],"email":email,"role":role}

def _remove_member(store,user,repo,uid):
 if user["role"]!="admin" and int(repo["owner_id"])!=int(user["id"]):raise PermissionError("repository owner permission required to manage members")
 if int(uid)==int(repo["owner_id"]):raise ValueError("repository owner membership cannot be removed")
 row=store.db.execute("SELECT u.email,m.role FROM ag_members m JOIN users u ON u.id=m.user_id WHERE m.repo_id=? AND m.tenant=? AND m.user_id=?",(repo["id"],user["tenant"],uid)).fetchone()
 if not row:raise ValueError("unknown repository member")
 with store.db:
  store.db.execute("DELETE FROM ag_members WHERE repo_id=? AND user_id=?",(repo["id"],uid))
  _event(store,user,repo["id"],"REPOSITORY_MEMBER_REMOVED",row["email"]+" role="+row["role"])
 return 200,{"removed_user_id":int(uid),"email":row["email"]}

def _branch_sha(repo,branch):
 return _git(["--git-dir",repo["path"],"rev-parse","--verify","refs/heads/"+_safe_branch(branch)])

def _create_pull(store,user,repo,d):
 title=str(d.get("title") or "").strip()[:160];src=_safe_branch(d.get("source_branch"));dst=_safe_branch(d.get("target_branch") or repo["default_branch"])
 if not title or src==dst:raise ValueError("pull request title and distinct branches required")
 source_sha=_branch_sha(repo,src);target_sha=_branch_sha(repo,dst)
 pid=str(uuid.uuid4());now=time.time()
 with store.db:
  store.db.execute("INSERT INTO ag_pulls(id,repo_id,tenant,title,source_branch,target_branch,state,created_by,created,source_sha,target_sha) VALUES(?,?,?,?,?,?,?,?,?,?,?)",(pid,repo["id"],user["tenant"],title,src,dst,"open",user["id"],now,source_sha,target_sha))
  _event(store,user,repo["id"],"PULL_REQUEST_OPENED",pid+" "+src+"@"+source_sha+" -> "+dst+"@"+target_sha)
 return 201,{"id":pid,"title":title,"source_branch":src,"target_branch":dst,"source_sha":source_sha,"target_sha":target_sha,"state":"open","created":now}

def _refresh_pull(store,user,repo,pid):
 pull=store.db.execute("SELECT * FROM ag_pulls WHERE id=? AND repo_id=? AND tenant=?"+store.fu(),(pid,repo["id"],user["tenant"])).fetchone()
 if not pull:raise ValueError("unknown pull request")
 if pull["state"]!="open":raise ValueError("only an open pull request can be refreshed")
 if user["role"]!="admin" and int(repo["owner_id"])!=int(user["id"]) and int(pull["created_by"])!=int(user["id"]):
  raise PermissionError("repository owner or pull request author permission required to refresh")
 source_sha=_branch_sha(repo,pull["source_branch"]);target_sha=_branch_sha(repo,pull["target_branch"])
 with store.db:
  store.db.execute("UPDATE ag_pulls SET source_sha=?,target_sha=? WHERE id=?",(source_sha,target_sha,pid))
  store.db.execute("DELETE FROM ag_reviews WHERE pull_id=?",(pid,))
  _event(store,user,repo["id"],"PULL_REQUEST_REFRESHED",pid+" "+source_sha+" -> "+target_sha+"; previous reviews cleared")
 return 200,{"id":pid,"source_sha":source_sha,"target_sha":target_sha,"reviews_cleared":True}

def _pulls(store,user,repo):
 rows=store.db.execute("SELECT * FROM ag_pulls WHERE repo_id=? AND tenant=? ORDER BY created DESC",(repo["id"],user["tenant"])).fetchall()
 out=[]
 for r in rows:
  d=dict(r);d["reviews"]=[dict(x) for x in store.db.execute("SELECT reviewer_id,decision,comment,created FROM ag_reviews WHERE pull_id=? ORDER BY created DESC",(r["id"],)).fetchall()]
  out.append(d)
 return 200,{"pulls":out}
def _review(store,user,repo,pid,d):
 pull=store.db.execute("SELECT * FROM ag_pulls WHERE id=? AND repo_id=? AND tenant=?"+store.fu(),(pid,repo["id"],user["tenant"])).fetchone()
 if not pull:raise ValueError("unknown pull request")
 if pull["state"]!="open":raise ValueError("pull request is not open")
 if repo.get("member_role") not in ("admin","owner","writer","reviewer"):raise PermissionError("repository reviewer permission required")
 if int(pull["created_by"])==int(user["id"]):raise PermissionError("pull request author cannot approve their own change")
 if not pull["source_sha"] or not pull["target_sha"]:raise ValueError("pull request lacks a pinned review snapshot; refresh it first")
 if _branch_sha(repo,pull["source_branch"])!=pull["source_sha"] or _branch_sha(repo,pull["target_branch"])!=pull["target_sha"]:
  raise ValueError("branch heads changed since pull request creation; refresh the pull request before review")
 decision=str(d.get("decision") or "")
 if decision not in ("approved","changes_requested","commented"):raise ValueError("invalid review decision")
 comment=str(d.get("comment") or "")[:2000]
 with store.db:
  store.db.execute("INSERT INTO ag_reviews(pull_id,tenant,reviewer_id,decision,comment,created) VALUES(?,?,?,?,?,?)",(pid,user["tenant"],user["id"],decision,comment,time.time()))
  _event(store,user,repo["id"],"PULL_REVIEW_"+decision.upper(),pid+" source="+pull["source_sha"]+" target="+pull["target_sha"])
 return 201,{"pull_id":pid,"decision":decision,"source_sha":pull["source_sha"],"target_sha":pull["target_sha"]}

def _merge(store,user,repo,pid,d):
 pull=store.db.execute("SELECT * FROM ag_pulls WHERE id=? AND repo_id=? AND tenant=?",(pid,repo["id"],user["tenant"])).fetchone()
 if not pull:raise ValueError("unknown pull request")
 if pull["state"]!="open":raise ValueError("pull request is not open")
 review=store.db.execute("SELECT decision,reviewer_id FROM ag_reviews WHERE pull_id=? AND tenant=? ORDER BY created DESC,id DESC LIMIT 1",(pid,user["tenant"])).fetchone()
 if not review or review["decision"]!="approved":raise PermissionError("latest pull request review must be approved")
 reviewer=store.db.execute("SELECT u.role AS user_role,m.role AS member_role FROM users u LEFT JOIN ag_members m ON m.user_id=u.id AND m.repo_id=? AND m.tenant=u.tenant WHERE u.id=? AND u.tenant=?",(repo["id"],review["reviewer_id"],user["tenant"])).fetchone()
 if not reviewer or store._disabled(review["reviewer_id"]) or (reviewer["user_role"]!="admin" and reviewer["member_role"] not in ("owner","writer","reviewer")):
  raise PermissionError("reviewer no longer has review permission; obtain current review")
 if user["role"]!="admin" and int(repo["owner_id"])!=int(user["id"]):raise PermissionError("repository owner permission required to merge")
 if not pull["source_sha"] or not pull["target_sha"]:raise ValueError("pull request lacks a pinned review snapshot; refresh it first")
 if _branch_sha(repo,pull["source_branch"])!=pull["source_sha"] or _branch_sha(repo,pull["target_branch"])!=pull["target_sha"]:
  raise ValueError("branch heads changed after approval; refresh and re-review before merge")
 work=_clone(repo)
 try:
  local_source=_git(["rev-parse","refs/remotes/origin/"+pull["source_branch"]],cwd=work)
  local_target=_git(["rev-parse","refs/remotes/origin/"+pull["target_branch"]],cwd=work)
  if local_source!=pull["source_sha"] or local_target!=pull["target_sha"]:
   raise ValueError("repository changed while preparing merge; refresh and re-review")
  _git(["config","user.name","Bugython Merge"],cwd=work)
  _git(["config","user.email","bugython-merge@localhost"],cwd=work)
  _git(["checkout",pull["target_branch"]],cwd=work)
  strategy=str(d.get("strategy") or "merge")
  if strategy not in ("merge","squash","ff"):raise ValueError("strategy must be merge, squash or ff")
  src="origin/"+pull["source_branch"]          # a fresh clone has no local branch for the source
  args=["merge","--no-edit",src] if strategy=="merge" else ["merge","--squash",src] if strategy=="squash" else ["merge","--ff-only",src]
  try:_git(args,cwd=work,timeout=30)
  except ValueError as e:
   try:_git(["merge","--abort"],cwd=work)
   except Exception:pass
   raise ValueError("merge conflict or non-fast-forward: "+str(e)[:300])
  if strategy=="squash":_git(["commit","-m","Squash merge: "+pull["title"]],cwd=work)
  sha=_git(["rev-parse","HEAD"],cwd=work);_git(["push","origin",pull["target_branch"]],cwd=work)
  with store.db:
   store.db.execute("UPDATE ag_pulls SET state='merged',merged_commit=? WHERE id=?",(sha,pid))
   _event(store,user,repo["id"],"PULL_REQUEST_MERGED",pid+" "+sha)
   payload={"type":"agentgit_merge","pull_id":pid,"repo_id":repo["id"],"commit":sha,"strategy":strategy,"actor":user["id"]}
   store.emit(user["tenant"],payload)
  return 200,{"state":"merged","commit":sha,"strategy":strategy,"receipt":"Bugython event chain appended"}
 finally:_cleanup(work)
def dispatch(method,path,user,d=None):
 if not enabled():return 503,{"error":"Local Git workspace is disabled; explicit local-only qualification opt-in required"}
 store=app.STORE;_ensure(store);d=d or {};p=[x for x in path.strip("/").split("/") if x]
 try:
  if p==["agentgit","repos"] and method=="GET":return _list_repos(store,user)
  if p==["agentgit","repos"] and method=="POST":return _create_repo(store,user,d)
  if len(p)>=3 and p[0]=="agentgit" and p[1]=="repos":
   review_only=(len(p)==6 and p[3]=="pulls" and p[5]=="review")
   repo=_repo(store,user,p[2],write=(method=="POST" and not review_only))
   if len(p)==4 and p[3]=="members" and method=="GET":return _list_members(store,user,repo)
   if len(p)==4 and p[3]=="members" and method=="POST":return _add_member(store,user,repo,d)
   if len(p)==6 and p[3]=="members" and p[5]=="remove" and method=="POST":return _remove_member(store,user,repo,p[4])
   if len(p)==4 and p[3]=="branches" and method=="GET":return _branches(repo)
   if len(p)==4 and p[3]=="branches" and method=="POST":return _create_branch(store,user,repo,d)
   if len(p)==4 and p[3]=="commits" and method=="GET":return _log(repo,d.get("branch"))
   if len(p)==4 and p[3]=="bundle" and method=="GET":return _bundle(repo)
   if len(p)==4 and p[3]=="events" and method=="GET":return _events(store,user,repo)
   if len(p)==5 and p[3]=="events" and p[4]=="verify" and method=="GET":return _verify_events(store,user,repo)
   if len(p)==5 and p[3]=="files" and method=="GET":return _tree(repo,p[4])
   if len(p)>=6 and p[3]=="file" and method=="GET":return _read_file(repo,p[4],unquote("/".join(p[5:])))
   if len(p)==6 and p[3]=="pulls" and p[5]=="diff" and method=="GET":return _pull_diff(store,user,repo,p[4])
   if len(p)==4 and p[3]=="files" and method=="POST":return _write_file(store,user,repo,d)
   if len(p)==4 and p[3]=="pulls" and method=="GET":return _pulls(store,user,repo)
   if len(p)==4 and p[3]=="pulls" and method=="POST":return _create_pull(store,user,repo,d)
   if len(p)==6 and p[3]=="pulls" and p[5]=="review" and method=="POST":return _review(store,user,repo,p[4],d)
   if len(p)==6 and p[3]=="pulls" and p[5]=="refresh" and method=="POST":return _refresh_pull(store,user,repo,p[4])
   if len(p)==6 and p[3]=="pulls" and p[5]=="merge" and method=="POST":return _merge(store,user,repo,p[4],d)
  return 404,{"error":"not found"}
 except PermissionError as e:return 403,{"error":str(e)}
 except (ValueError,TypeError) as e:return 400,{"error":str(e)}
 except (OSError,subprocess.TimeoutExpired) as e:return 503,{"error":"local Git service unavailable: "+str(e)[:300]}
