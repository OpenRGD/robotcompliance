import copy
import unittest
from semantic import ResearchQuery, GRAPH_SHA, RELEASE, REQUEST, PACKET, decode, MAX_REQUEST, graph
class SemanticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s=ResearchQuery()
    def req(self,op,**kw):
        return {"version":"rc-query-v1","graph_sha256":GRAPH_SHA,"operation":op,**kw}
    def search(self,text,**kw):
        return self.s.execute(self.req("search",text=text,offset=0,limit=20,**kw))
    def inspect(self,id,mode="neighbors",offset=0,limit=20):
        return self.s.execute(self.req("inspect",node_id=id,mode=mode,offset=offset,limit=limit))
    def packet(self,id="RC-P001"):
        return self.s.execute(self.req("prepare_outline",outline_id=id))
    def test_schemas(self):
        REQUEST.check_schema(REQUEST.schema);PACKET.check_schema(PACKET.schema)
    def test_graph_pin(self):
        self.assertEqual(self.s.g["content_sha256"],GRAPH_SHA)
    def test_search_exact(self):
        self.assertEqual(self.search("rc-std-035")["items"][0]["id"],"RC-STD-035")
    def test_search_tokens(self):
        self.assertIn("RC-STD-035",{x["id"] for x in self.search("EN 50742",kind="standard_edition")["items"]})
    def test_search_normalization(self):
        self.assertEqual(self.search("ＥＮ 50742",kind="standard_edition")["items"],self.search("en 50742",kind="standard_edition")["items"])
    def test_search_kind(self):
        self.assertTrue(all(x["kind"]=="claim" for x in self.search("robot",kind="claim")["items"]))
    def test_search_empty_not_absence(self):
        v=self.search("zzyyxxnotrecorded")
        self.assertEqual(v["page"]["total"],0);self.assertIn("do not establish absence",v["limitation"])
    def test_search_page(self):
        r=self.req("search",text="robot",offset=0,limit=1)
        a=self.s.execute(r);r["offset"]=1;b=self.s.execute(r)
        self.assertEqual(a["page"]["next_offset"],1)
        self.assertNotEqual(a["items"][0]["id"],b["items"][0]["id"])
    def test_inspect_endpoint_closure(self):
        v=self.inspect("RC-EHSR-024","requirement",limit=4)
        ids={n["id"] for n in v["nodes"]}
        self.assertIn("RC-EHSR-024",ids)
        self.assertTrue(all(e["from"] in ids and e["to"] in ids for e in v["edges"]))
        self.assertEqual(len(v["edges"]),4)
    def test_inspect_page(self):
        a=self.inspect("RC-EHSR-024","requirement",limit=4)
        b=self.inspect("RC-EHSR-024","requirement",offset=4,limit=4)
        self.assertEqual(a["page"]["next_offset"],4)
        self.assertFalse({e["id"] for e in a["edges"]}&{e["id"] for e in b["edges"]})
    def test_provenance(self):
        v=self.inspect("RC-STD-035","standard")
        for e in v["edges"]:
            o=e["origin"]
            self.assertEqual(o["git_blob"],self.s.g["inputs"][o["input"]]["git_blob"])
            self.assertIn(self.s.g["baseline_commit"],o["repository_url"])
            self.assertIn("pointer",o)
    def test_no_mr_citation(self):
        v=self.inspect("RC-STD-035","standard",limit=50)
        self.assertFalse(any(n["kind"]=="oj_citation" for n in v["nodes"]))
    def test_obsolete_label(self):
        self.assertIn("obsolete",self.search("RC-C-005")["items"][0]["label"])
    def test_obsolete_content(self):
        v=self.inspect("RC-C-005","claim",limit=50)
        a=next(n for n in v["nodes"] if n["id"]=="RC-C-005")
        self.assertEqual(a["attributes"]["currentness"],"OBSOLETE_DATE_DO_NOT_REUSE")
        self.assertNotIn("record",a["attributes"])
    def test_all_seven_outlines(self):
        for i in range(1,8):
            with self.subTest(i=i):
                p=self.packet(f"RC-P{i:03d}")
                self.assertEqual(self.s.verify_packet(p),p)
                self.assertTrue(p["claims"]);self.assertTrue(p["bibliography"])
                self.assertEqual(p["state"],"OUTLINE_ONLY_NO_CMS_WRITE")
    def test_packet_source_verification(self):
        p=self.packet("RC-P003")
        self.assertTrue(all(x["verified_at"] is None and x["verification_status"]=="UNVERIFIED_FOR_CMS" for x in p["bibliography"]))
        self.assertTrue(all(x["claim_ids"] for x in p["bibliography"]))
    def test_packet_determinism(self):
        self.assertEqual(graph.canonical(self.packet()),graph.canonical(self.packet()))
    def test_no_publication_fields(self):
        p=self.packet()
        self.assertEqual(p["authority"]["editorial"],"HOLD")
        self.assertEqual(p["target_domain"],"robotcompliance.eu")
        self.assertFalse({"site_id","content_id","version_id","actor_id","publish","grant"}&set(p))
    def test_stale_snapshot(self):
        r=self.req("search",text="robot",offset=0,limit=10);r["graph_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"request schema"):self.s.execute(r)
    def test_unknown_operation(self):
        with self.assertRaisesRegex(ValueError,"request schema"):self.s.execute(self.req("publish",outline_id="RC-P001"))
    def test_cross_site(self):
        with self.assertRaisesRegex(ValueError,"request schema"):self.s.execute(self.req("prepare_outline",outline_id="RC-P001",site="worldactionmodels"))
    def test_unknown_outline(self):
        with self.assertRaisesRegex(ValueError,"request schema"):self.packet("RC-C-092")
    def test_injected_grant(self):
        with self.assertRaisesRegex(ValueError,"request schema"):self.s.execute(self.req("prepare_outline",outline_id="RC-P001",approved=True))
    def test_invalid_page(self):
        for limit in (0,51,True):
            with self.subTest(limit=limit),self.assertRaisesRegex(ValueError,"request schema"):
                self.s.execute(self.req("search",text="robot",offset=0,limit=limit))
    def test_wrong_kind(self):
        with self.assertRaisesRegex(ValueError,"wrong query node kind"):self.inspect("F03","standard")
    def test_unknown_node(self):
        with self.assertRaisesRegex(ValueError,"unknown node"):self.inspect("missing")
    def test_duplicate_key(self):
        with self.assertRaisesRegex(ValueError,"duplicate JSON key"):decode(b'{"operation":"search","operation":"publish"}',MAX_REQUEST)
    def test_size_bound(self):
        with self.assertRaisesRegex(ValueError,"input size"):decode(b"x"*(MAX_REQUEST+1),MAX_REQUEST)
    def test_punctuation_only(self):
        with self.assertRaisesRegex(ValueError,"search tokens"):self.search("???")
    def test_packet_tamper(self):
        p=self.packet();p["title"]="changed"
        with self.assertRaisesRegex(ValueError,"packet digest"):self.s.verify_packet(p)
    def test_packet_resealed_tamper(self):
        p=self.packet();p["title"]="changed";p["packet_sha256"]=graph.digest({k:v for k,v in p.items() if k!="packet_sha256"})
        with self.assertRaisesRegex(ValueError,"differs from canonical"):self.s.verify_packet(p)
    def test_packet_false_attestation(self):
        p=self.packet();p["bibliography"][0]["verified_at"]="2026-12-17"
        with self.assertRaisesRegex(ValueError,"packet schema"):self.s.verify_packet(p)
    def test_packet_false_approval(self):
        p=self.packet();p["authority"]["editorial"]="APPROVED"
        with self.assertRaisesRegex(ValueError,"packet schema"):self.s.verify_packet(p)
if __name__=="__main__":
    unittest.main()
