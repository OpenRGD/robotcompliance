import copy
import unittest
from projection import manifest, project, read_pinned, ROOT, git_blob, safe_url

class Projection(unittest.TestCase):
    def setUp(self):
        self.selection = manifest()
        self.rows = project()

    def test_selected_metadata_only(self):
        self.assertEqual(len(self.rows),14)
        self.assertEqual(len({r["slug"] for r in self.rows}),14)
        self.assertEqual(sum(len(r["references"]) for r in self.rows),11)
        expected = {"slug","designation","topic","domain","lifecycle","kind","issuer","publisher_url","observed_on","publication_month","md_evidence","references"}
        for row in self.rows:
            self.assertEqual(set(row),expected)
            self.assertIn(row["observed_on"],{"2026-12-11","2026-12-17"})
            for ref in row["references"]:
                self.assertEqual(set(ref),{"reference","relationship","locator"})

    def test_corrected_publisher_link(self):
        row = next(r for r in self.rows if r["designation"] == "ISO 12100:2010")
        self.assertEqual(row["publisher_url"], "https://www.iso.org/standard/51528.html")

    def test_editions_and_partial_sets(self):
        rows = {r["designation"]:r for r in self.rows}
        self.assertEqual(rows["ISO 14118:2017"]["references"][0]["reference"],"EN ISO 14118:2018")
        self.assertEqual(rows["IEC 60204-1:2016+AMD1:2021 CSV"]["md_evidence"],"partial")
        self.assertEqual(rows["ISO 10218-1:2025"]["references"][1]["relationship"],"earlier_edition_same_family")
        for designation in ("ISO/DIS 12100.3","ISO 13482 edition 2","EN 50742:2026"):
            self.assertEqual(rows[designation]["md_evidence"],"not_included")
            self.assertFalse(rows[designation]["references"])
        self.assertEqual(rows["ISO 13482 edition 2"]["lifecycle"],"under_publication")

    def test_reject_edition_drift(self):
        self.selection["records"][0]["designation"]="ISO 12100:2027"
        with self.assertRaises(ValueError):
            project(selection=self.selection)

    def test_reject_duplicate_and_unknown(self):
        self.selection["records"].append(copy.deepcopy(self.selection["records"][0]))
        with self.assertRaises(ValueError):
            project(selection=self.selection)
        self.selection["records"][-1]["id"]="RC-STD-999"
        with self.assertRaises(ValueError):
            project(selection=self.selection)

    def test_reject_cross_edition_evidence(self):
        self.selection["records"][0]["oj_ids"]=["RC-OJ-002"]
        with self.assertRaises(ValueError):
            project(selection=self.selection)

    def test_reject_project_evidence(self):
        self.selection["records"][-2]["oj_ids"]=["RC-OJ-004"]
        with self.assertRaises(ValueError):
            project(selection=self.selection)

    def test_reject_pin_and_mode_drift(self):
        self.selection["admission"]="PUBLIC"
        with self.assertRaises(ValueError):
            project(selection=self.selection)
        self.selection=manifest()
        self.selection["inputs"]["registry"]["git_blob"]="0"*40
        with self.assertRaises(ValueError):
            project(selection=self.selection)
        with self.assertRaises(ValueError):
            read_pinned(ROOT,self.selection["inputs"]["registry"])

    def test_reject_unapproved_link(self):
        for url in ("javascript:alert(1)","https://www.iso.org.evil.invalid/","http://www.iso.org/","https://user@www.iso.org/"):
            with self.assertRaises(ValueError):
                safe_url(url)

if __name__=="__main__":
    unittest.main()
