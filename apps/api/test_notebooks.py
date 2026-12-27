"""RC28: educational notebooks with a simulated kernel (no code is executed)."""
import test_security as base


class Notebooks(base.Sec):
    def make(self, token=None, title="Lab 1"):
        st, nb = self.q("/notebooks", {"title": title}, token or self.h)
        self.assertEqual(st, 201)
        return nb

    def add(self, nid, source, kind="code", token=None, lang=None):
        body = {"kind": kind, "source": source}
        if lang:
            body["lang"] = lang
        st, c = self.q("/notebooks/%d/cells" % nid, body, token or self.h)
        self.assertEqual(st, 201)
        return c

    def test_create_add_run_and_read_back(self):
        nb = self.make()
        self.assertEqual(len(nb["cells"]), 1)                 # starter markdown cell
        self.assertTrue(nb["simulated_kernel"])
        c = self.add(nb["id"], "df = pd.read_csv('train.csv')\ndf.head()")
        st, res = self.q("/notebooks/%d/cells/%d/run" % (nb["id"], c["id"]), {}, self.h)
        self.assertEqual(st, 200)
        self.assertTrue(res["simulated"])
        self.assertEqual(res["output"]["kind"], "table")
        self.assertEqual(res["output"]["caption"], "df.head()")
        self.assertEqual(res["vars"][0]["name"], "df")
        st, again = self.q("/notebooks/%d" % nb["id"], t=self.h)
        cell = [x for x in again["cells"] if x["id"] == c["id"]][0]
        self.assertEqual(cell["runs"], 1)
        self.assertEqual(cell["output"]["output"]["kind"], "table")
        self.assertTrue(cell["output"]["simulated"])

    def test_the_kernel_is_a_rule_table_not_an_interpreter(self):
        nb = self.make()
        c = self.add(nb["id"], "roc_auc_score(y, preds)")
        _, res = self.q("/notebooks/%d/cells/%d/run" % (nb["id"], c["id"]), {}, self.h)
        self.assertEqual(res["output"]["kind"], "metrics")
        self.assertEqual(res["output"]["title"], "Validation results")
        c2 = self.add(nb["id"], "import os\nos.system('rm -rf /')")
        _, res2 = self.q("/notebooks/%d/cells/%d/run" % (nb["id"], c2["id"]), {}, self.h)
        self.assertEqual(res2["output"]["kind"], "text")      # nothing ran — a canned answer
        self.assertTrue(res2["simulated"])

    def test_edit_clears_output_and_delete_removes_the_cell(self):
        nb = self.make()
        c = self.add(nb["id"], "print('hello')")
        self.q("/notebooks/%d/cells/%d/run" % (nb["id"], c["id"]), {}, self.h)
        st, edited = self.q("/notebooks/%d/cells/%d" % (nb["id"], c["id"]), {"source": "print('bye')"}, self.h)
        self.assertEqual(st, 200)
        self.assertIsNone(edited["output"])
        self.assertEqual(self.q("/notebooks/%d/cells/%d/delete" % (nb["id"], c["id"]), {}, self.h)[0], 200)
        _, nb2 = self.q("/notebooks/%d" % nb["id"], t=self.h)
        self.assertNotIn(c["id"], [x["id"] for x in nb2["cells"]])

    def test_run_all_runs_code_cells_in_order(self):
        nb = self.make()
        self.add(nb["id"], "# a note", kind="markdown")
        self.add(nb["id"], "print('first')")
        self.add(nb["id"], "df.describe()")
        st, out = self.q("/notebooks/%d/run" % nb["id"], {}, self.h)
        self.assertEqual(st, 200)
        kinds = [r["output"]["kind"] for r in out["results"]]
        self.assertEqual(kinds, ["text", "table"])

    def test_markdown_cells_do_not_run(self):
        nb = self.make()
        md = nb["cells"][0]
        self.assertEqual(md["kind"], "markdown")
        self.assertEqual(self.q("/notebooks/%d/cells/%d/run" % (nb["id"], md["id"]), {}, self.h)[0], 400)

    def test_ipynb_export_carries_the_cells_and_marks_the_kernel_simulated(self):
        nb = self.make()
        c = self.add(nb["id"], "df.describe()")
        self.q("/notebooks/%d/cells/%d/run" % (nb["id"], c["id"]), {}, self.h)
        st, nb_json = self.q("/notebooks/%d/export" % nb["id"], t=self.h)
        self.assertEqual(st, 200)
        self.assertEqual(nb_json["nbformat"], 4)
        self.assertEqual(nb_json["nbformat_minor"], 5)
        self.assertTrue(nb_json["metadata"]["bugython"]["simulated_kernel"])
        kinds = [c["cell_type"] for c in nb_json["cells"]]
        self.assertEqual(kinds, ["markdown", "code"])
        code = nb_json["cells"][1]
        self.assertEqual(code["execution_count"], 1)
        self.assertEqual(code["outputs"][0]["output_type"], "display_data")

    def test_kaggle_external_package_has_cli_metadata_and_no_simulated_outputs(self):
        import base64, io, json, zipfile
        nb = self.make()
        cell = self.add(nb["id"], "print('hosted execution only')")
        self.q("/notebooks/%d/cells/%d/run" % (nb["id"], cell["id"]), {}, self.h)
        self.add(nb["id"], "console.log('preserve JavaScript as text')", lang="javascript")
        self.add(nb["id"], "echo preserve-bash-as-text", lang="bash")
        st, pack = self.q("/notebooks/%d/external-export" % nb["id"],
                          {"provider":"kaggle"}, self.h)
        self.assertEqual(st, 200)
        self.assertEqual(pack["execution_status"], "not_executed")
        raw = base64.b64decode(pack["base64"])
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            self.assertIn("notebook.ipynb", z.namelist())
            self.assertIn("kernel-metadata.json", z.namelist())
            self.assertIn("kaggle_kernel.sh", z.namelist())
            self.assertIn("proof_ledger.jsonl", z.namelist())
            notebook = json.loads(z.read("notebook.ipynb"))
            meta = json.loads(z.read("kernel-metadata.json"))
            readme = z.read("README.md").decode()
            self.assertEqual(meta["id"], "YOUR_KAGGLE_USERNAME/bugython-notebook")
            self.assertTrue(notebook["metadata"]["bugython"]["preview_outputs_removed"])
            self.assertEqual(pack["manifest"]["non_python_cells_as_markdown"], 2)
            fenced = [x for x in notebook["cells"] if x.get("metadata", {}).get("bugython_original_language")]
            self.assertEqual({x["metadata"]["bugython_original_language"] for x in fenced}, {"javascript", "bash"})
            code = [x for x in notebook["cells"] if x["cell_type"]=="code"][0]
            self.assertIsNone(code["execution_count"])
            self.assertEqual(code["outputs"], [])
            self.assertIn("bash kaggle_kernel.sh push .", readme)
            self.assertIn("0600", readme)
            self.assertIn("kaggle kernels push", z.read("kaggle_kernel.sh").decode())
            self.assertNotIn("kaggle.json", z.namelist())

    def test_colab_external_package_is_uploadable_and_does_not_claim_execution(self):
        import base64, io, json, zipfile
        nb = self.make()
        st, pack = self.q("/notebooks/%d/external-export" % nb["id"],
                          {"provider":"colab"}, self.h)
        self.assertEqual(st, 200)
        self.assertFalse(pack["manifest"]["remote_execution_performed"])
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(pack["base64"]))) as z:
            self.assertIn("notebook.ipynb", z.namelist())
            self.assertNotIn("kernel-metadata.json", z.namelist())
            readme = z.read("README.md").decode()
            self.assertIn("File -> Upload notebook", readme)
            self.assertIn("no official remote Colab execution API", readme)
            notebook = json.loads(z.read("notebook.ipynb"))
            self.assertTrue(notebook["metadata"]["bugython"]["preview_outputs_removed"])

    def test_external_export_rejects_unknown_provider_and_cross_tenant_access(self):
        nb = self.make()
        self.assertEqual(self.q("/notebooks/%d/external-export" % nb["id"],
                                {"provider":"unknown"}, self.h)[0], 400)
        self.s.create_user("other-notebook@x.io", base.PW, "hunter")
        other = self.s.login("other-notebook@x.io", base.PW)
        self.assertEqual(self.q("/notebooks/%d/external-export" % nb["id"],
                                {"provider":"kaggle"}, other)[0], 400)

    def test_restart_clears_outputs_and_run_counts(self):
        nb = self.make()
        c = self.add(nb["id"], "print('hi')")
        self.q("/notebooks/%d/cells/%d/run" % (nb["id"], c["id"]), {}, self.h)
        st, res = self.q("/notebooks/%d/restart" % nb["id"], {}, self.h)
        self.assertEqual(st, 200)
        self.assertTrue(res["simulated_kernel"])
        _, again = self.q("/notebooks/%d" % nb["id"], t=self.h)
        cell = [x for x in again["cells"] if x["id"] == c["id"]][0]
        self.assertIsNone(cell["output"])
        self.assertEqual(cell["runs"], 0)

    def test_bash_and_javascript_cells_use_their_own_simulators(self):
        nb = self.make()
        b = self.add(nb["id"], "pwd\nwhoami\nls", lang="bash")
        st, res = self.q("/notebooks/%d/cells/%d/run" % (nb["id"], b["id"]), {}, self.h)
        self.assertEqual(st, 200)
        self.assertIn("/kaggle/working", res["output"]["text"])
        self.assertIn("bugython", res["output"]["text"])
        j = self.add(nb["id"], "console.log('hello from js')", lang="javascript")
        _, res2 = self.q("/notebooks/%d/cells/%d/run" % (nb["id"], j["id"]), {}, self.h)
        self.assertEqual(res2["output"]["text"], "hello from js")
        self.assertTrue(res2["simulated"])
        bad = self.q("/notebooks/%d/cells" % nb["id"], {"kind": "code", "source": "x", "lang": "rust"}, self.h)
        self.assertEqual(bad[0], 400)

    def test_a_bash_scan_outside_localhost_is_refused(self):
        nb = self.make()
        b = self.add(nb["id"], "scan 10.0.0.5", lang="bash")
        _, res = self.q("/notebooks/%d/cells/%d/run" % (nb["id"], b["id"]), {}, self.h)
        self.assertIn("outside the authorized scope", res["output"]["text"])

    def test_each_run_appends_a_hash_chained_receipt(self):
        nb = self.make()
        c = self.add(nb["id"], "print('one')")
        self.q("/notebooks/%d/cells/%d/run" % (nb["id"], c["id"]), {}, self.h)
        self.q("/notebooks/%d/cells/%d/run" % (nb["id"], c["id"]), {}, self.h)
        st, rec = self.q("/notebooks/%d/receipts" % nb["id"], t=self.h)
        self.assertEqual(st, 200)
        rows = rec["receipts"]
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["seq"], 2)                 # newest first
        self.assertEqual(rows[0]["prev"], rows[1]["hash"])   # chained
        self.assertEqual(rows[1]["prev"], "GENESIS")

    def test_custom_workspace_receipts_are_tenant_scoped_and_hash_chained(self):
        nb = self.make()
        st, first = self.q("/notebooks/%d/receipts" % nb["id"],
                           {"action": "KALI_CHECK", "detail": "nmap v7.94 catalog acknowledged; scope=127.0.0.1"},
                           self.h)
        self.assertEqual(st, 201)
        self.assertEqual(first["receipt"]["action"], "KALI_CHECK")
        self.assertEqual(first["receipt"]["prev"], "GENESIS")
        st, second = self.q("/notebooks/%d/receipts" % nb["id"],
                            {"action": "TOOL_SCAN", "detail": "search_documents CLEAN"},
                            self.h)
        self.assertEqual(st, 201)
        self.assertEqual(second["receipt"]["prev"], first["receipt"]["hash"])
        st, rows = self.q("/notebooks/%d/receipts" % nb["id"], t=self.h)
        self.assertEqual(st, 200)
        self.assertEqual(rows["receipts"][0]["action"], "TOOL_SCAN")
        self.assertEqual(rows["receipts"][0]["prev"], rows["receipts"][1]["hash"])
        self.assertEqual(self.q("/notebooks/%d/receipts" % nb["id"],
                                {"action": "bad action", "detail": "no"}, self.h)[0], 400)
        self.s.create_user("audit-other@x.io", base.PW, "sponsor")
        other = self.s.login("audit-other@x.io", base.PW)
        self.assertEqual(self.q("/notebooks/%d/receipts" % nb["id"],
                                {"action": "KALI_CHECK", "detail": "cross tenant"}, other)[0], 400)

    def test_tenant_isolation_and_auth(self):
        nb = self.make()
        self.s.create_user("o@x.io", base.PW, "sponsor")
        other = self.s.login("o@x.io", base.PW)
        self.assertEqual(self.q("/notebooks/%d" % nb["id"], t=other)[0], 400)
        self.assertEqual(self.q("/notebooks", t=other)[1]["notebooks"], [])
        self.assertEqual(self.q("/notebooks")[0], 401)
        self.assertEqual(self.q("/notebooks/catalog", t=self.h)[0], 200)


    def test_source_export_strips_outputs_and_is_deterministic(self):
        import base64, hashlib, io, json, zipfile
        nb=self.make()
        py=self.add(nb["id"],"print('local fixture')")
        self.add(nb["id"],"echo harmless",lang="bash")
        self.q("/notebooks/%d/cells/%d/run"%(nb["id"],py["id"]),{},self.h)
        path="/notebooks/%d/external-export"%nb["id"]
        for provider in ("kaggle","colab"):
            st, first=self.q(path,{"provider":provider},self.h)
            self.assertEqual(st,200)
            self.assertEqual(first["execution_status"],"not_executed")
            self.assertEqual(self.q(path,{"provider":provider},self.h)[1]["base64"],first["base64"])
            with zipfile.ZipFile(io.BytesIO(base64.b64decode(first["base64"]))) as archive:
                data=archive.read("notebook.ipynb")
                doc=json.loads(data)
                manifest=json.loads(archive.read("bugython_external_manifest.json"))
                self.assertEqual(hashlib.sha256(data).hexdigest(),manifest["notebook_sha256"])
                self.assertFalse(manifest["remote_execution_performed"])
                self.assertEqual(len({c["id"] for c in doc["cells"]}),len(doc["cells"]))
                code=[c for c in doc["cells"] if c["cell_type"]=="code"]
                self.assertEqual(len(code),1)
                self.assertEqual(code[0]["outputs"],[])
                self.assertIsNone(code[0]["execution_count"])
                if provider=="colab":
                    self.assertNotIn("kaggle_kernel.sh",archive.namelist())
                    self.assertNotIn("kernel-metadata.json",archive.namelist())
                else:
                    self.assertIn("kaggle_kernel.sh",archive.namelist())
                    self.assertIn("kernel-metadata.json",archive.namelist())
        self.assertEqual(self.q(path,{"provider":"unknown"},self.h)[0],400)

    def test_external_export_is_tenant_scoped_for_admin_and_requires_auth(self):
        nb=self.make()
        path="/notebooks/%d/external-export"%nb["id"]
        self.s.create_user("otheradmin@outside.test",base.PW,"admin","isolated-other-tenant")
        token=self.s.login("otheradmin@outside.test",base.PW)
        self.assertEqual(self.q(path,{"provider":"colab"},token)[0],400)
        self.assertEqual(self.q(path,{"provider":"colab"})[0],401)

for _n in [n for n in dir(base.Sec) if n.startswith("test_")]:
    setattr(Notebooks, _n, None)
