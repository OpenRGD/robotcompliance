import copy
import unittest
from collections import Counter
from graph import build, query, validate_graph, verified_export, digest, canonical, read_inputs, AUTHORITY

class KnowledgeGraphTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g=build(); cls.n={n["id"]:n for n in cls.g["nodes"]}
        cls.e=cls.g["edges"]; cls.count=Counter(n["kind"] for n in cls.n.values())
    def edges(self,p):
        return [e for e in self.e if e["predicate"]==p]
    def reseal(self,g):
        from graph import stats
        g["stats"]=stats(g)
        g["content_sha256"]=digest({k:v for k,v in g.items() if k!="content_sha256"})
        return g
    def mutation(self,func):
        g=copy.deepcopy(self.g);func(g);return self.reseal(g)
    def test_exact_inputs(self):
        self.assertEqual(len(self.g["inputs"]),29)
    def test_deterministic(self):
        self.assertEqual(canonical(self.g),canonical(build()))
    def test_export_verify(self):
        self.assertEqual(verified_export(self.g)["content_sha256"],self.g["content_sha256"])
    def test_claim_inventory(self):
        self.assertEqual(self.count["claim"],92)
        self.assertEqual(sum(n["attributes"]["admission"]=="FROZEN_CANDIDATE" for n in self.n.values() if n["kind"]=="claim"),91)
    def test_correction(self):
        r=query(self.g,"RC-C-005","claim")
        self.assertIn("RC-C-092",{n["id"] for n in r["nodes"]})
        self.assertEqual(self.n["RC-C-092"]["attributes"]["admission"],"PROPOSED_SUCCESSOR_NOT_ADMITTED")
    def test_requirements(self):
        self.assertEqual((self.count["requirement"],self.count["ehsr"],self.count["provision"]),(40,243,71))
    def test_operators_docs_modules_categories_retention(self):
        self.assertEqual(tuple(self.count[k] for k in ("operator_duty","document_slot","module_step","category","retention_rule")),(64,68,23,33,18))
    def test_scenarios(self):
        self.assertEqual((self.count["scenario"],self.count["change_scenario"]),(6,12))
        self.assertEqual(self.count["scenario_risk"],25)
    def test_fixture_isolation(self):
        self.assertEqual(sum(self.count[k] for k in ("fixture_configuration","fixture_function","fixture_evidence")),17)
        self.assertEqual(len(self.edges("SYNTHETIC_IMPACT_LINK")),17)
        self.assertTrue(all(e["from"].startswith("fixture:")==e["to"].startswith("fixture:") for e in self.e))
    def test_evidence_requests(self):
        self.assertTrue(self.count["evidence_request"]>300)
        self.assertTrue(all(n["attributes"]["collection_state"]=="NOT_COLLECTED" for n in self.n.values() if n["kind"]=="evidence_request"))
    def test_oj_regime(self):
        self.assertEqual(self.count["oj_citation"],15)
        self.assertEqual({e["to"] for e in self.edges("OJ_UNDER_LEGAL_ACT")},{"act:2006/42/EC"})
    def test_standard_edition_relationships(self):
        r=query(self.g,"RC-STD-002","standard")
        cites=[n["attributes"]["relationship"] for n in r["nodes"] if n["kind"]=="oj_citation"]
        self.assertEqual(sorted(cites),["earlier_edition_same_family","exact_edition"])
    def test_partial_iec(self):
        r=query(self.g,"RC-STD-009","standard")
        self.assertEqual({n["attributes"]["relationship"] for n in r["nodes"] if n["kind"]=="oj_citation"},{"partial_reference_set"})
    def test_adoption_not_citation(self):
        r=query(self.g,"RC-STD-010","standard")
        self.assertTrue(any(n["kind"]=="national_adoption" for n in r["nodes"]))
        self.assertEqual([n["attributes"]["relationship"] for n in r["nodes"] if n["kind"]=="oj_citation"],["partial_reference_set"])
    def test_en_50742(self):
        r=query(self.g,"RC-STD-035","standard")
        self.assertFalse(any(n["kind"]=="oj_citation" for n in r["nodes"]))
        self.assertEqual(sum(n["kind"]=="publisher_scope_expectation" for n in r["nodes"]),3)
    def test_ehsr_query(self):
        r=query(self.g,"RC-EHSR-024","requirement")
        self.assertTrue(any(n["kind"]=="document_slot" for n in r["nodes"]))
        self.assertTrue(any(n["kind"]=="evidence_request" for n in r["nodes"]))
    def test_hotel_query(self):
        r=query(self.g,"F03","scenario")
        self.assertIn("fall",{n["label"] for n in r["nodes"] if n["kind"]=="scenario_risk"})
        self.assertTrue(any(n["kind"]=="standard_edition" for n in r["nodes"]))
    def test_change_query(self):
        r=query(self.g,"CH-03","scenario")
        self.assertTrue(any(n["kind"]=="scenario" for n in r["nodes"]))
        self.assertTrue(any(n["kind"]=="document_slot" for n in r["nodes"]))
    def test_monitor_impact(self):
        r=query(self.g,"RC-MON-02","impact")
        self.assertIn("RC-C-030",{n["id"] for n in r["nodes"]})
        self.assertTrue(any(n["kind"]=="editorial_outline" for n in r["nodes"]))
        self.assertEqual(r["authority"],AUTHORITY)
    def test_announcement_not_actual(self):
        self.assertEqual(self.n["RC-WATCH-MR-OJ-01"]["attributes"]["state"],"AWAIT_AUTHENTIC_OJ")
    def test_unknown_node(self):
        with self.assertRaisesRegex(ValueError,"unknown node"):query(self.g,"missing")
    def test_wrong_query_kind(self):
        with self.assertRaisesRegex(ValueError,"wrong query node kind"):query(self.g,"F03","standard")
    def test_bad_digest(self):
        g=copy.deepcopy(self.g);g["nodes"][0]["label"]="tampered"
        with self.assertRaisesRegex(ValueError,"graph digest"):validate_graph(g)
    def test_dangling_edge(self):
        g=self.mutation(lambda v:v["edges"][0].update(to="missing"))
        with self.assertRaisesRegex(ValueError,"dangling edge"):validate_graph(g)
    def test_unknown_predicate(self):
        g=self.mutation(lambda v:v["edges"][0].update(predicate="PROVES_COMPLIANCE"))
        with self.assertRaisesRegex(ValueError,"edge schema"):validate_graph(g)
    def test_authority_forgery(self):
        g=self.mutation(lambda v:v["authority"].update(product_conformity="APPROVED"))
        with self.assertRaisesRegex(ValueError,"graph scope"):validate_graph(g)
    def test_request_promotion(self):
        def change(v):
            next(n for n in v["nodes"] if n["kind"]=="evidence_request")["attributes"]["collection_state"]="COLLECTED"
        with self.assertRaisesRegex(ValueError,"requests not evidence"):validate_graph(self.mutation(change))
    def test_cross_regime(self):
        def change(v):
            e=next(e for e in v["edges"] if e["predicate"]=="OJ_UNDER_LEGAL_ACT")
            e["to"]="act:2023/1230";e["id"]="edge:"+digest({k:x for k,x in e.items() if k!="id"})
        with self.assertRaisesRegex(ValueError,"no cross-regime"):validate_graph(self.mutation(change))
    def test_relabel_forgery(self):
        g=self.mutation(lambda v:v["nodes"][0].update(label="changed label"))
        with self.assertRaisesRegex(ValueError,"export differs"):verified_export(g)
    def test_origin_pointer(self):
        _,_,data=read_inputs()
        g=self.mutation(lambda v:v["nodes"][0]["origins"][0].update(pointer="/does-not-exist"))
        with self.assertRaises((ValueError,KeyError,IndexError)):validate_graph(g,data)
if __name__=="__main__":
    unittest.main()
