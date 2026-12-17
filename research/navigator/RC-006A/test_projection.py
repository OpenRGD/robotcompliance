import unittest
from build import project, render, semantic, graph, PINS, ROOT
class ProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d=project()
    def test_exact_snapshot(self):
        self.assertEqual(self.d["graph_sha256"],semantic.GRAPH_SHA)
        self.assertEqual(self.d["authority"],graph.AUTHORITY)
    def test_deterministic(self):
        self.assertEqual(graph.canonical(self.d),graph.canonical(project()))
    def test_six_analogues(self):
        self.assertEqual(set(self.d["scenarios"]),{f"F{i:02d}" for i in range(1,7)})
        self.assertTrue(all(x["state"]=="FICTIONAL_ANALOGUE_NOT_PRODUCT_ASSESSMENT" for x in self.d["scenarios"].values()))
    def test_twelve_changes(self):
        self.assertEqual(len(self.d["changes"]),12)
        for x in self.d["changes"].values():self.assertIn(x["id"],self.d["scenarios"][x["parent"]]["changes"])
    def test_references(self):
        for s in self.d["scenarios"].values():
            self.assertTrue(set(s["standards"])<=set(self.d["standards"]))
            self.assertTrue(set(s["requirements"]+s["ehsrs"])<=set(self.d["requirements"]))
        for s in self.d["changes"].values():
            self.assertTrue(set(s["documents"])<=set(self.d["documents"]))
            self.assertTrue(set(s["ehsrs"])<=set(self.d["requirements"]))
        for r in self.d["requirements"].values():self.assertTrue(set(r["documents"])<=set(self.d["documents"]))
    def test_all_tasks_have_claims(self):
        for t in self.d["tasks"]:self.assertTrue(t["claim_ids"] and set(t["claim_ids"])<=set(self.d["claims"]))
    def test_claim_scope(self):
        self.assertNotIn("RC-C-005",self.d["claims"])
        self.assertTrue(all(x["state"]=="HOLD" and x["source_refs"] and x["origins"] for x in self.d["claims"].values()))
    def test_standard_scope(self):
        self.assertTrue(all(s["mr_citation"]=="NOT_VERIFIED" for s in self.d["standards"].values()))
        self.assertTrue(all(c["legal_act"]=="2006/42/EC" and c["coverage_state"]=="UNASSESSED" for s in self.d["standards"].values() for c in s["oj_observations"]))
        self.assertEqual(self.d["standards"]["RC-STD-035"]["oj_observations"],[])
    def test_unreviewed_owner_screens(self):
        x=self.d["unreviewed_screens"]
        self.assertEqual(x["route"]["state"],"HOLD_SCOPE")
        self.assertEqual(x["role"]["state"],"HOLD_ROLE")
        self.assertFalse(x["route"]["release_authorised"])
        self.assertFalse(x["role"]["release_authorised"])
        self.assertTrue(all(x[k].startswith("HOLD_") for k in ("machinery_change","ai_change","certificate")))
    def test_html_single_file(self):
        h=render(self.d)
        self.assertEqual(h.count("<script"),3)
        self.assertNotIn("__RC_DATA__",h)
        self.assertIn("connect-src 'none'",h)
        self.assertIn("noindex,nofollow",h)
        self.assertNotIn('<script src=',h)
    def test_inert_payload(self):
        d=dict(self.d);d["probe"]="</script><img src=x>"
        h=render(d)
        self.assertNotIn(d["probe"],h)
        self.assertIn(r"\u003c/script\u003e",h)
    def test_projection_digest(self):
        self.assertEqual(self.d["projection_sha256"],graph.digest({k:v for k,v in self.d.items() if k!="projection_sha256"}))
if __name__=="__main__":unittest.main()
