import copy
import unittest
from intake import scan, intake, catalogue, search, sha, canonical, load_baseline, unique_json

def fixture(references):
    return ("<html><body><table><tr><th>No.</th><th>Reference</th><th>Restriction</th><th>Coverage</th></tr>"+
            "".join(f"<tr><td>{i}</td><td>{ref}</td><td></td><td></td></tr>" for i,ref in enumerate(references,1))+
            "</table></body></html>").encode()

def config(raw, count):
    return {"schema":"rc-oj-intake-v1","source":{"kind":"SYNTHETIC","url":"https://example.invalid/synthetic-oj",
        "act":None,"celex":None,"legal_base":"2023/1230","publication_date":None,"effective_date":None,
        "observed_on":"2026-12-19","sha256":sha(raw)},"tables":[{"table":1,"annex":"Synthetic annex","expected_rows":count+1,
        "reference_col":2,"number_col":1,"restriction_col":3,"coverage_col":4,"skips":[{"row":1,"reason":"header"}]}]}

class Intake(unittest.TestCase):
    def setUp(self):
        self.raw=fixture(["EN ISO 12100:2010","EN ISO 10218-1:2025","EN ISO 10218-1:2011",
                          "EN IEC 62061:2021 + EN IEC 62061:2021/A1:2024","EN 50742:2026",
                          "EN ISO 12100:2027","EN 99999:2026","EN ISO 12100:2010"])
        self.cfg=config(self.raw,8)
    def test_baseline(self):
        r,o=load_baseline()
        self.assertEqual(len(r["records"]),34)
        self.assertEqual(len(o["citations"]),15)
    def test_scan_inventory_and_hash(self):
        s=scan(self.raw)
        self.assertEqual(s["source_sha256"],sha(self.raw))
        row=s["tables"][0]["rows"][1]
        self.assertEqual(row["cells"][1]["text"],"EN ISO 12100:2010")
        self.assertEqual(row["sha256"],sha(canonical({k:v for k,v in row.items() if k!="sha256"})))
    def test_exact_match_separate_earlier_and_partial(self):
        c=intake(self.raw,self.cfg)
        by={x["md_id"]:x for x in c["md_comparison"]}
        self.assertEqual(by["RC-OJ-002"]["candidate_row_ids"],["1:3"])
        self.assertEqual(by["RC-OJ-013"]["candidate_row_ids"],["1:4"])
        self.assertEqual(by["RC-OJ-011"]["candidate_row_ids"],["1:5"])
        self.assertEqual(by["RC-OJ-001"]["candidate_row_ids"],["1:2","1:9"])
        self.assertEqual(by["RC-OJ-003"]["comparison"],"NOT_OBSERVED_IN_SUBMITTED_ROWS")
        self.assertEqual(c["counts"]["registry_editions_screened"],35)
        self.assertEqual(c["counts"]["duplicate_simple_reference_sets"],1)
        self.assertEqual(c["registry_screen"][-1]["candidate_row_ids"],["1:6"])
        self.assertFalse(c["complete_annex_review"])
        self.assertEqual(c["editorial_state"],"HOLD")
        self.assertEqual(c["source_state"],"SYNTHETIC_ONLY")
    def test_preliminary_has_no_authority(self):
        cfg=copy.deepcopy(self.cfg); cfg["source"].update(kind="PRELIMINARY",url="https://single-market-economy.ec.europa.eu/document/download/test_en")
        c=intake(self.raw,cfg)
        self.assertEqual(c["source_state"],"PRELIMINARY_ONLY")
        self.assertTrue(all(x["publication_state"]=="HOLD" for x in c["rows"]))
        cfg["source"]["publication_date"]="2026-12-31"
        with self.assertRaises(ValueError): intake(self.raw,cfg)
    def test_declared_oj_not_authenticity(self):
        cfg=copy.deepcopy(self.cfg)
        cfg["source"].update(kind="OJ_ACT",url="https://eur-lex.europa.eu/eli/dec_impl/2026/9999/oj/eng",
                             act="2026/9999",celex="32026D9999",publication_date="2026-12-31",observed_on="2027-01-01")
        c=intake(self.raw,cfg)
        self.assertEqual(c["source_state"],"DECLARED_OJ_SOURCE_REVIEW_PENDING")
        self.assertFalse(c["source_authenticity_reviewed"])
        self.assertEqual(c["editorial_state"],"HOLD")
        cfg["source"]["observed_on"]="2026-12-19"
        with self.assertRaises(ValueError): intake(self.raw,cfg)
    def test_digest_and_wrong_regime(self):
        with self.assertRaises(ValueError): intake(self.raw+b" ",self.cfg)
        self.cfg["source"]["legal_base"]="2006/42/EC"
        with self.assertRaises(ValueError): intake(self.raw,self.cfg)
    def test_wrong_oj_url_identity(self):
        self.cfg["source"].update(kind="OJ_ACT",url="https://eur-lex.europa.eu/eli/dec_impl/2026/2015/oj/eng",
                                  act="2026/9999",celex="32026D9999",publication_date="2026-12-31",observed_on="2027-01-01")
        with self.assertRaises(ValueError): intake(self.raw,self.cfg)
    def test_table_drift_duplicate_mapping_and_bad_columns(self):
        self.cfg["tables"][0]["expected_rows"]=999
        with self.assertRaises(ValueError): intake(self.raw,self.cfg)
        self.cfg=config(self.raw,8);self.cfg["tables"].append(copy.deepcopy(self.cfg["tables"][0]))
        with self.assertRaises(ValueError): intake(self.raw,self.cfg)
        self.cfg=config(self.raw,8);self.cfg["tables"][0]["reference_col"]=5
        with self.assertRaises(ValueError): intake(self.raw,self.cfg)
    def test_merged_and_unknown_layout(self):
        raw=self.raw.replace(b"<td>1</td>",b'<td rowspan="2">1</td>',1)
        with self.assertRaises(ValueError): intake(raw,config(raw,8))
        with self.assertRaises(ValueError): scan(b"%PDF-1.7")
    def test_ambiguous_text_not_matched(self):
        raw=fixture(["EN ISO 12100:2010 Safety of machinery"])
        c=intake(raw,config(raw,1))
        self.assertEqual(c["rows"][0]["reference_format"],"NEEDS_REVIEW")
        self.assertEqual(c["counts"]["md_rows_with_exact_text"],0)
    def test_coverage_and_dates_not_inferred(self):
        raw=fixture(["EN ISO 12100:2010"]).replace(b"<td></td><td></td>",b"<td>Example limitation</td><td>Example coverage</td>")
        c=intake(raw,config(raw,1))
        r=c["rows"][0]
        self.assertEqual(r["restriction_cell"],"Example limitation")
        self.assertEqual(r["coverage_state"],"TEXT_OBSERVED_REVIEW_PENDING")
        self.assertIsNone(r["row_effective_date"])
        self.assertIsNone(r["row_withdrawal_date"])
    def test_scale_and_pagination(self):
        raw=fixture([f"EN {90000+i}:2026" for i in range(800)])
        c=intake(raw,config(raw,800));index=catalogue(c)
        self.assertEqual(c["counts"]["selected_rows"],800)
        self.assertEqual(c["counts"]["md_rows_with_exact_text"],0)
        self.assertEqual(len(search(index,offset=700,limit=100)["rows"]),100)
        self.assertEqual(search(index,"EN 90799:2026")["total"],1)
        with self.assertRaises(ValueError): search(index,limit=101)
        self.assertEqual(canonical(c),canonical(intake(raw,config(raw,800))))
    def test_duplicate_json_and_missing_rows(self):
        with self.assertRaises(ValueError): unique_json(b'{"x":1,"x":2}')
        self.cfg["tables"][0]["skips"]=[{"row":1,"reason":""}]
        with self.assertRaises(ValueError): intake(self.raw,self.cfg)
if __name__=="__main__":
    unittest.main()
