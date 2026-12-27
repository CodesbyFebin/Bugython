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
    kind TEXT, source TEXT, output TEXT, runs INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS notebook_cells_nb ON notebook_cells(notebook_id, pos);
"""

STARTER_MD = ("# New notebook\n\nWrite notes here, and Python cells below. "
              "The kernel is **simulated** — no code is executed.")


def _ready(store):
    if getattr(store, "_nb_ready", False):
        return
    if not getattr(store, "is_pg", False):
        store.db.executescript(TABLES)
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
    with store.db:
        cur = store.db.execute("INSERT INTO notebook_cells(notebook_id,pos,kind,source) VALUES(?,?,?,?)",
                               (nid, pos, kind, str(d.get("source") or "")))
        _touch(store, nid)
        cid = cur.lastrowid
    return 201, {"id": cid, "pos": pos, "kind": kind, "source": str(d.get("source") or ""), "output": None, "runs": 0}


def edit_cell(store, user, nid, cid, d):
    _ready(store)
    _nb(store, user, nid)
    _cell(store, nid, cid)
    with store.db:
        store.db.execute("UPDATE notebook_cells SET source=?, output=NULL WHERE id=?", (str(d.get("source") or ""), cid))
        _touch(store, nid)
    return 200, {"id": cid, "source": str(d.get("source") or ""), "output": None}


def delete_cell(store, user, nid, cid, d):
    _ready(store)
    _nb(store, user, nid)
    _cell(store, nid, cid)
    with store.db:
        store.db.execute("DELETE FROM notebook_cells WHERE id=?", (cid,))
        _touch(store, nid)
    return 200, {"deleted": cid}


def _run_one(store, cell, score):
    if cell["kind"] != "code":
        return None
    res = kernel.run_cell(cell["source"], score)
    with store.db:
        store.db.execute("UPDATE notebook_cells SET output=?, runs=runs+1 WHERE id=?",
                         (json.dumps(res), cell["id"]))
    return {"cell_id": cell["id"], **res}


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
            results.append(_run_one(store, c, score))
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
        if method == "POST":
            if path == "/notebooks":
                return create_notebook(store, user, data or {})
            if len(parts) == 3 and parts[0] == "notebooks" and parts[2] == "cells":
                return add_cell(store, user, int(parts[1]), data or {})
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
