# Notebook — educational notebooks with a simulated kernel

Ported from the Huntstrong Notebook reference (uploaded 2026-12-27): the cell model, the
rule-table "kernel", the variables panel and the runtime / dataset / model lists.

**Nothing is executed.** `apps/api/notebook_kernel.py` matches a cell's source against a
fixed rule table and answers a canned output — `text`, `table`, `bars` or `metrics` — plus
the variables it would have defined. No `eval`, no subprocess, no interpreter. Every run
result carries `simulated: true`, and the page says so in its heading and its banner.

## API (prefix `/notebooks`, any signed-in user, tenant-scoped)

| Endpoint | What |
| --- | --- |
| `GET /notebooks` | my tenant's notebooks |
| `POST /notebooks` `{title}` | create (adds a starter markdown cell) |
| `GET /notebooks/catalog` | runtimes, datasets, models (educational samples) |
| `GET /notebooks/<id>` | one notebook with its cells |
| `POST /notebooks/<id>/cells` `{kind, source}` | add a `code` or `markdown` cell |
| `POST /notebooks/<id>/cells/<cid>` `{source}` | edit (clears the stored output) |
| `POST /notebooks/<id>/cells/<cid>/delete` | delete |
| `POST /notebooks/<id>/cells/<cid>/run` | run one code cell (simulated) |
| `POST /notebooks/<id>/run` | run every code cell in order (simulated) |
| `GET /notebooks/<id>/export` | nbformat 4.5 `.ipynb` export; outputs marked `bugython.simulated_kernel: true` |
| `POST /notebooks/<id>/restart` | restart the simulated kernel — clears every stored output and run count |

## SPA

`#/notebook` — notebook list, cell editor (textarea, Run / Delete), output rendering for
the four output kinds, a variables table, add code/markdown cell and Run all.

## What it is not

A real kernel. Executing notebook code would be an execution path and stays disabled with
the rest of the runtime (`POST /exec/jobs` is 403). If a real kernel is ever qualified it
must go through the same signed preflight → admission → lease path.

## From the built artifact (2026-12-27)

The compiled single-file HTML of the HuntStrong Notebook (`huntstrong_notebook` records
collection) adds two things the React source did not show, both now implemented here:
`.ipynb` export (nbformat 4.5, `Download .ipynb` in the page) and a kernel restart that
clears outputs.
