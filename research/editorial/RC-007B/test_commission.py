import copy
import unittest
from commission import Commission,AUTH,graph

class EditorialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=Commission();cls.drafts,cls.queue=cls.c.build()
    def test_queue(self):
        self.assertEqual(len(self.queue["queue"]),7)
        self.assertEqual(sum(r["state"]=="MANUSCRIPT_PREPARED_REVIEW_REQUIRED" for r in self.queue["queue"]),3)
    def test_determinism(self):
        self.assertEqual(graph.canonical(self.c.build()),graph.canonical((self.drafts,self.queue)))
    def test_exact_drafts(self):
        for d in self.drafts.values():self.assertEqual(self.c.verify(d),d)
    def test_source_rows(self):
        for d in self.drafts.values():
            self.assertTrue(d["source_rows"])
            self.assertTrue(all(x["verified_at"] is None and x["verification_status"]=="UNVERIFIED_FOR_CMS" for x in d["source_rows"]))
            nums={r["row_number"] for r in d["source_rows"]}
            self.assertTrue(all(set(s["source_numbers"])<=nums and s["source_numbers"] for s in d["section_provenance"]))
    def test_authority(self):
        for d in self.drafts.values():
            self.assertEqual(d["authority"],AUTH)
            self.assertEqual(d["body"]["format"],"markdown_v1")
            self.assertEqual(d["target"]["binding"],"NOT_ADMITTED")
            self.assertFalse({"site_id","actor_id","content_id","expected_version_id","publish"}&set(d))
    def test_actual_text(self):
        for d in self.drafts.values():
            self.assertGreater(len(d["body"]["markdown"]),2000)
            self.assertNotIn("{{",d["body"]["markdown"])
    def test_experiment_scope(self):
        b=self.drafts["RC-P007"]["body"]["markdown"]
        self.assertIn("58.3%",b);self.assertIn("same synthetic fixture",b);self.assertIn("does not estimate a real-world",b)
    def test_announcement_not_citation(self):
        b=self.drafts["RC-P004"]["body"]["markdown"]
        self.assertIn("planned Official Journal publication date",b)
        self.assertIn("has not acquired and checked the authentic final decision",b)
    def test_reject_foreign_claim(self):
        doc=self.c.load_doc("RC-P001");doc["sections"][0]["claim_ids"].append("RC-C-090")
        with self.assertRaisesRegex(ValueError,"claim coverage"):self.c.draft(doc)
    def test_reject_historical_without_update(self):
        doc=self.c.load_doc("RC-P004")
        next(x for x in doc["sections"] if "RC-C-006" in x["claim_ids"])["supplemental_source_ids"]=[]
        with self.assertRaisesRegex(ValueError,"historical claim"):self.c.draft(doc)
    def test_reject_foreign_source(self):
        doc=self.c.load_doc("RC-P001");doc["sections"][0]["supplemental_source_ids"].append("MISSING")
        with self.assertRaisesRegex(ValueError,"supplemental reference"):self.c.draft(doc)
    def test_reject_injected_site(self):
        doc=self.c.load_doc("RC-P001");doc["site_code"]="worldactionmodels"
        with self.assertRaisesRegex(ValueError,"manuscript fields"):self.c.draft(doc)
    def test_reject_resealed_approval(self):
        d=copy.deepcopy(self.drafts["RC-P001"]);d["authority"]["editorial"]="APPROVED";d["draft_sha256"]=graph.digest({k:v for k,v in d.items() if k!="draft_sha256"})
        with self.assertRaisesRegex(ValueError,"differs"):self.c.verify(d)
    def test_reject_false_attestation(self):
        d=copy.deepcopy(self.drafts["RC-P004"]);d["source_rows"][0]["verified_at"]="2026-12-18"
        with self.assertRaisesRegex(ValueError,"differs"):self.c.verify(d)
    def test_reject_tampered_body(self):
        d=copy.deepcopy(self.drafts["RC-P007"]);d["body"]["markdown"]="changed"
        with self.assertRaisesRegex(ValueError,"differs"):self.c.verify(d)
if __name__=="__main__":unittest.main()
