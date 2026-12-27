"""Notebooks (RC28) — educational notebooks with a **simulated** kernel.

A notebook is a list of cells (`markdown` or `code`). Running a code cell goes through
`notebook_kernel.run_cell`, a deterministic rule table that answers canned outputs and
the variables it would have defined. **No code is executed** — every run result carries
`simulated: true`, and the page says so.

Endpoints (prefix `/notebooks`, any signed-in user, tenant-scoped):

    GET  /notebooks                       list my tenant's notebooks
    POST /notebooks            {title}    create (a starter markdown cell is added)
    GET  /notebooks/catalog               runtimes, datasets, models (educational samples)
    GET  /notebooks/<id>                  one notebook with its cells
    GET  /notebooks/<id>/export           nbformat 4.5 (.ipynb), outputs marked simulated
    POST /notebooks/<id>/cells {kind, source}
    POST /notebooks/<id>/cells/<cid>      {source}  edit a cell (clears its output)
    POST /notebooks/<id>/cells/<cid>/delete
    POST /notebooks/<id>/cells/<cid>/run  run one code cell (simulated)
    POST /notebooks/<id>/run              run every code cell in order (simulated)
    POST /notebooks/<id>/restart          clear every stored output and run count
"""
import json, time

import app
import notebook_kernel as kernel

GET_PATHS = set()          # routed by prefix from server.py
POST_PATHS = set()

TABLES = """
CREATE TABLE IF NOT EXISTS notebooks(id INTEGER PRIMARY KEY, tenant TEXT, owner INTEGER, title TEXT,
    created REAL, updated REAL);
CREATE TABLE IF NOT EXISTS notebook_cells(id INTEGER PRIMARY KEY, notebook_id INTEGER, pos INTEGER,
    kind TEXT, source TEXT, output TEXT, runs INTEGER DEFAULT 0, lang TEXT DEFAULT 'python');
CREATE TABLE IF NOT EXISTS notebook_receipts(id INTEGER PRIMARY KEY, notebook_id INTEGER, seq INTEGER,
    hash TEXT, prev TEXT, actor TEXT, action TEXT, detail TEXT, ts REAL);
CREATE INDEX IF NOT EXISTS notebook_cells_nb ON notebook_cells(notebook_id, pos);
"""

STARTER_MD = ("# New notebook\n\nWrite notes here, and Python cells below. "
              "The kernel is **simulated** — no code is executed.")


def _ready(store):
    if getattr(store, "_nb_ready", False):
        return
    if not getattr(store, "is_pg", False):
        store.db.executescript(TABLES)
        try:                                   # older databases: add the language column
            store.db.execute("ALTER TABLE notebook_cells ADD COLUMN lang TEXT DEFAULT 'python'")
        except Exception:
            pass
        store.db.commit()
    store._nb_ready = True


def _nb(store, user, nid):
    r = store.db.execute("SELECT * FROM notebooks WHERE id=?", (nid,)).fetchone()
    if not r or (user["role"] != "admin" and r["tenant"] != user["tenant"]):
        raise ValueError("unknown notebook")
    return dict(r)


def _cell(store, nid, cid):
    r = store.db.execute("SELECT * FROM notebook_cells WHERE id=? AND notebook_id=?", (cid, nid)).fetchone()
    if not r:
        raise ValueError("unknown cell")
    return dict(r)


def _cells(store, nid):
    rows = store.db.execute("SELECT * FROM notebook_cells WHERE notebook_id=? ORDER BY pos, id", (nid,)).fetchall()
    return [{"id": r["id"], "pos": r["pos"], "kind": r["kind"], "source": r["source"],
             "lang": (r["lang"] or "python") if "lang" in r.keys() else "python",
             "output": json.loads(r["output"]) if r["output"] else None, "runs": r["runs"]} for r in rows]


def _touch(store, nid):
    store.db.execute("UPDATE notebooks SET updated=? WHERE id=?", (time.time(), nid))


# ------------------------------------------------------------------ handlers

def list_notebooks(store, user):
    _ready(store)
    rows = store.db.execute("SELECT * FROM notebooks WHERE tenant=? ORDER BY updated DESC LIMIT 100",
                            (user["tenant"],)).fetchall()
    out = []
    for r in rows:
        n = store.db.execute("SELECT COUNT(*) FROM notebook_cells WHERE notebook_id=?", (r["id"],)).fetchone()[0]
        out.append({"id": r["id"], "title": r["title"], "cells": n, "created": r["created"], "updated": r["updated"]})
    return 200, {"notebooks": out, "simulated_kernel": True}


def create_notebook(store, user, d):
    _ready(store)
    title = str(d.get("title") or "Untitled notebook").strip()[:120] or "Untitled notebook"
    now = time.time()
    with store.db:
        cur = store.db.execute("INSERT INTO notebooks(tenant,owner,title,created,updated) VALUES(?,?,?,?,?)",
                               (user["tenant"], user["id"], title, now, now))
        nid = cur.lastrowid
        store.db.execute("INSERT INTO notebook_cells(notebook_id,pos,kind,source) VALUES(?,?,?,?)",
                         (nid, 0, "markdown", STARTER_MD))
    return 201, get_notebook(store, user, nid)[1]


def get_notebook(store, user, nid):
    _ready(store)
    nb = _nb(store, user, nid)
    return 200, {"id": nb["id"], "title": nb["title"], "created": nb["created"], "updated": nb["updated"],
                 "cells": _cells(store, nid), "simulated_kernel": True,
                 "kernel_note": kernel.SIMULATED}


def catalog(store, user):
    return 200, {"runtimes": kernel.RUNTIMES, "datasets": kernel.DATASETS, "models": kernel.MODELS,
                 "simulated_kernel": True}


def add_cell(store, user, nid, d):
    _ready(store)
    _nb(store, user, nid)
    kind = str(d.get("kind") or "code")
    if kind not in ("code", "markdown"):
        raise ValueError("kind must be code or markdown")
    pos = store.db.execute("SELECT COALESCE(MAX(pos), -1) + 1 FROM notebook_cells WHERE notebook_id=?",
                           (nid,)).fetchone()[0]
    lang = str(d.get("lang") or "python")
    if lang not in kernel.LANGS:
        raise ValueError("lang must be one of " + ", ".join(kernel.LANGS))
    with store.db:
        cur = store.db.execute("INSERT INTO notebook_cells(notebook_id,pos,kind,source,lang) VALUES(?,?,?,?,?)",
                               (nid, pos, kind, str(d.get("source") or ""), lang))
        _touch(store, nid)
        cid = cur.lastrowid
    return 201, {"id": cid, "pos": pos, "kind": kind, "source": str(d.get("source") or ""), "lang": lang,
                 "output": None, "runs": 0}


def edit_cell(store, user, nid, cid, d):
    _ready(store)
    _nb(store, user, nid)
    _cell(store, nid, cid)
    lang = d.get("lang")
    if lang is not None and lang not in kernel.LANGS:
        raise ValueError("lang must be one of " + ", ".join(kernel.LANGS))
    with store.db:
        if lang is None:
            store.db.execute("UPDATE notebook_cells SET source=?, output=NULL WHERE id=?",
                             (str(d.get("source") or ""), cid))
        else:
            store.db.execute("UPDATE notebook_cells SET source=?, output=NULL, lang=? WHERE id=?",
                             (str(d.get("source") or ""), lang, cid))
        _touch(store, nid)
    return 200, {"id": cid, "source": str(d.get("source") or ""), "output": None, "lang": lang or "python"}


def delete_cell(store, user, nid, cid, d):
    _ready(store)
    _nb(store, user, nid)
    _cell(store, nid, cid)
    with store.db:
        store.db.execute("DELETE FROM notebook_cells WHERE id=?", (cid,))
        _touch(store, nid)
    return 200, {"deleted": cid}


def _receipt(store, nid, actor, action, detail):
    """Append one hash-chained receipt: hash = sha256(prev + action + detail + seq)."""
    import hashlib
    last = store.db.execute("SELECT seq, hash FROM notebook_receipts WHERE notebook_id=? ORDER BY seq DESC LIMIT 1",
                            (nid,)).fetchone()
    seq = (last["seq"] + 1) if last else 1
    prev = last["hash"] if last else "GENESIS"
    h = hashlib.sha256(("%s|%s|%s|%d" % (prev, action, detail, seq)).encode()).hexdigest()
    store.db.execute("INSERT INTO notebook_receipts(notebook_id,seq,hash,prev,actor,action,detail,ts) VALUES(?,?,?,?,?,?,?,?)",
                     (nid, seq, h, prev, actor, action, detail, time.time()))
    return h


def _run_one(store, cell, score, actor="user", nid=None):
    if cell["kind"] != "code":
        return None
    lang = cell.get("lang") or "python"
    res = kernel.run(cell["source"], score, lang)
    with store.db:
        store.db.execute("UPDATE notebook_cells SET output=?, runs=runs+1 WHERE id=?",
                         (json.dumps(res), cell["id"]))
        _receipt(store, nid or cell["notebook_id"], actor, "run",
                 "cell %d (%s) %s" % (cell["id"], lang, res["output"]["kind"]))
    return {"cell_id": cell["id"], **res}


def list_receipts(store, user, nid):
    _ready(store)
    _nb(store, user, nid)
    rows = store.db.execute("SELECT * FROM notebook_receipts WHERE notebook_id=? ORDER BY seq DESC LIMIT 200",
                            (nid,)).fetchall()
    return 200, {"receipts": [{"seq": r["seq"], "hash": r["hash"], "prev": r["prev"], "actor": r["actor"],
                               "action": r["action"], "detail": r["detail"], "ts": r["ts"]} for r in rows],
                 "simulated_kernel": True}


def record_receipt(store, user, nid, d):
    """Append a tenant-scoped, hash-chained workspace action receipt."""
    _ready(store)
    _nb(store, user, nid)
    action = str(d.get("action") or "").strip().upper()
    detail = str(d.get("detail") or "").strip()
    if not action or len(action) > 48 or not all(c.isalnum() or c == "_" for c in action):
        raise ValueError("action must be 1-48 uppercase letters, digits or underscores")
    if not detail or len(detail) > 1000:
        raise ValueError("detail must be 1-1000 characters")
    actor = str(user.get("email") or user.get("id") or "authenticated-user")[:254]
    with store.db:
        digest = _receipt(store, nid, actor, action, detail)
        _touch(store, nid)
        row = store.db.execute(
            "SELECT seq, hash, prev, actor, action, detail, ts FROM notebook_receipts WHERE notebook_id=? AND hash=?",
            (nid, digest),
        ).fetchone()
    return 201, {"receipt": {"seq": row["seq"], "hash": row["hash"], "prev": row["prev"],
                              "actor": row["actor"], "action": row["action"],
                              "detail": row["detail"], "ts": row["ts"]}}


def export_ipynb(store, user, nid):
    """nbformat 4.5 export. Outputs are the simulated ones; the metadata says so."""
    _ready(store)
    nb = _nb(store, user, nid)
    cells = []
    for c in _cells(store, nid):
        src = c["source"].splitlines(keepends=True) or [""]
        if c["kind"] == "markdown":
            cells.append({"cell_type": "markdown", "metadata": {}, "source": src})
            continue
        outs = []
        if c["output"]:
            o = c["output"]["output"]
            if o.get("kind") == "text":
                outs.append({"output_type": "stream", "name": "stdout",
                             "text": (o.get("text") or "").splitlines(keepends=True) or [""]})
            else:
                outs.append({"output_type": "display_data", "metadata": {},
                             "data": {"application/json": json.dumps(o)}})
        cells.append({"cell_type": "code", "execution_count": c["runs"] or None, "metadata": {},
                      "outputs": outs, "source": src})
    return 200, {
        "nbformat": 4, "nbformat_minor": 5,
        "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                     "language_info": {"name": "python"},
                     "bugython": {"simulated_kernel": True, "note": kernel.SIMULATED}},
        "cells": cells,
    }


def restart(store, user, nid, d):
    """Kernel restart: clear every stored output and run count (the kernel is a rule table)."""
    _ready(store)
    _nb(store, user, nid)
    with store.db:
        store.db.execute("UPDATE notebook_cells SET output=NULL, runs=0 WHERE notebook_id=?", (nid,))
        _receipt(store, nid, "user", "restart", "kernel restart")
        _touch(store, nid)
    return 200, {"restarted": nid, "simulated_kernel": True}


def run_cell(store, user, nid, cid, d):
    _ready(store)
    _nb(store, user, nid)
    cell = _cell(store, nid, cid)
    if cell["kind"] != "code":
        raise ValueError("only code cells run")
    score = float(d.get("score", 0.8124))
    _touch(store, nid)
    return 200, _run_one(store, cell, score)


def run_all(store, user, nid, d):
    _ready(store)
    _nb(store, user, nid)
    score = float(d.get("score", 0.8124))
    results = []
    for c in _cells(store, nid):
        if c["kind"] == "code":
            results.append(_run_one(store, c, score, nid=nid))
    _touch(store, nid)
    return 200, {"results": results, "simulated_kernel": True}


# ------------------------------------------------------------------ dispatch

def dispatch(method, path, user, data=None):
    store = app.STORE
    _ready(store)
    parts = [p for p in path.strip("/").split("/") if p]
    try:
        if method == "GET":
            if path.rstrip("/") == "/notebooks":
                return list_notebooks(store, user)
            if path.rstrip("/") == "/notebooks/catalog":
                return catalog(store, user)
            if len(parts) == 2 and parts[0] == "notebooks":
                return get_notebook(store, user, int(parts[1]))
            if len(parts) == 3 and parts[0] == "notebooks" and parts[2] == "export":
                return export_ipynb(store, user, int(parts[1]))
            if len(parts) == 3 and parts[0] == "notebooks" and parts[2] == "receipts":
                return list_receipts(store, user, int(parts[1]))
        if method == "POST":
            if path == "/notebooks":
                return create_notebook(store, user, data or {})
            if len(parts) == 3 and parts[0] == "notebooks" and parts[2] == "cells":
                return add_cell(store, user, int(parts[1]), data or {})
            if len(parts) == 3 and parts[0] == "notebooks" and parts[2] == "receipts":
                return record_receipt(store, user, int(parts[1]), data or {})
            if len(parts) == 3 and parts[0] == "notebooks" and parts[2] == "run":
                return run_all(store, user, int(parts[1]), data or {})
            if len(parts) == 3 and parts[0] == "notebooks" and parts[2] == "restart":
                return restart(store, user, int(parts[1]), data or {})
            if len(parts) == 4 and parts[0] == "notebooks" and parts[2] == "cells":
                return edit_cell(store, user, int(parts[1]), int(parts[3]), data or {})
            if len(parts) == 5 and parts[0] == "notebooks" and parts[2] == "cells":
                nid, cid = int(parts[1]), int(parts[3])
                if parts[4] == "delete":
                    return delete_cell(store, user, nid, cid, data or {})
                if parts[4] == "run":
                    return run_cell(store, user, nid, cid, data or {})
        return 404, {"error": "not found"}
    except PermissionError as e:
        return 403, {"error": str(e)}
    except ValueError as e:
        return 400, {"error": str(e)}
