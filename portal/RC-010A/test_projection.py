import copy
import unittest
from projection import read_inputs,project,from_report,reviewed_status,timeline,owner,HERE,watch_state

class Projection(unittest.TestCase):
    def setUp(self):
        self.c,self.o,self.obs=read_inputs()
        self.r=owner.load(HERE/"run-receipt.json")
        self.t=owner.load(HERE/"reviewed-events.json")
    def report(self):
        when="2026-12-31T07:00:00+00:00"
        rows=[]
        for r in self.r["results"]:
            rows.append({**r,"error":"HTTP_429" if r["status"]=="SOURCE_ERROR" else None,"last_good_at":None,
                         "previous_fingerprint":None,"observed_fingerprint":None,"details":{"candidate_refs":["UNREVIEWED_RAW_FEED"]},
                         "claim_refs":["RC-C-001"],"standard_refs":["RC-STD-001"],"priority":"P0"})
        return {"version":1,"run_id":50299999999,"previous_run_id":50298511069,"checked_at":when,"config_sha256":owner.digest(self.c),
                "outcome":"PARTIAL_SOURCE_ACCESS","successful_observations":3,"source_count":10,"results":rows,
                "review_queue":[{"candidate":"UNREVIEWED_RAW_FEED"}],"event_watch":{"id":self.c["expected_event"]["id"],"announced_date":self.c["expected_event"]["date"],
                "state":"DUE_REVIEW_NOT_PROOF_OF_PUBLICATION","actual_oj_publication":None,"official_decision_id":None},"authority":owner.AUTHORITY.copy()}
    def test_project_real_receipt(self):
        d=project()
        self.assertEqual(len(d["calendar"]),4)
        self.assertEqual(len(d["history"]),5)
        self.assertEqual(d["status"]["successful_observations"],3)
        self.assertEqual(len(d["status"]["rows"]),10)
        self.assertEqual(sum(r["status"]=="SOURCE_ERROR" for r in d["status"]["rows"]),7)
        self.assertEqual(d["calendar"][0]["kind"],"expected_event")
    def test_report_candidate_does_not_publish(self):
        r=from_report(self.c,self.report(),50299999999,"a"*40)
        self.assertEqual(r["review_state"],"PENDING_REVIEW")
        self.assertNotIn("UNREVIEWED_RAW_FEED",str(r))
        self.assertNotIn("RC-C-",str(r))
        with self.assertRaises(ValueError): reviewed_status(self.c,r)
    def test_reject_false_count_and_missing_or_duplicate_source(self):
        for v in [2,10]:
            r=copy.deepcopy(self.r);r["successful_observations"]=v
            with self.assertRaises(ValueError): reviewed_status(self.c,r)
        r=copy.deepcopy(self.r);r["results"][1]=r["results"][0]
        with self.assertRaises(ValueError): reviewed_status(self.c,r)
        r=copy.deepcopy(self.r);r["results"].pop()
        with self.assertRaises(ValueError): reviewed_status(self.c,r)
    def test_reject_config_run_and_authority_drift(self):
        for delta in [{"config_sha256":"0"*64},{"run_id":7},{"authority":{}}]:
            r=self.report();r.update(delta)
            with self.assertRaises(ValueError): from_report(self.c,r,50299999999,"a"*40)
    def test_due_is_not_publication(self):
        self.assertEqual(watch_state(self.c,"2026-12-31T00:00:00+00:00"),"DUE_REVIEW_NOT_PROOF_OF_PUBLICATION")
        r=self.report();r["event_watch"]["actual_oj_publication"]="2026-12-31"
        with self.assertRaises(ValueError): from_report(self.c,r,50299999999,"a"*40)
        t=copy.deepcopy(self.t);next(x for x in t["events"] if x["id"]=="mr-oj-watch")["kind"]="published_act"
        with self.assertRaises(ValueError): timeline(self.c,self.o,self.obs,t)
    def test_date_and_source_controls(self):
        for update in [{"date":"2026-12-30"},{"kind":"legal_date"},{"sources":[{"url":"https://eur-lex.europa.eu.evil.invalid/","locator":"x"}]}]:
            t=copy.deepcopy(self.t);next(x for x in t["events"] if x["id"]=="mr-oj-watch").update(update)
            with self.assertRaises(ValueError): timeline(self.c,self.o,self.obs,t)
    def test_real_input_requires_successor(self):
        o=copy.deepcopy(self.obs);o["actual_publication"]="2026-12-31"
        with self.assertRaises(ValueError): timeline(self.c,self.o,o,self.t)
    def test_reject_future_observation(self):
        t=copy.deepcopy(self.t);t["events"][0]["date"]="2027-02-01"
        with self.assertRaises(ValueError): timeline(self.c,self.o,self.obs,t)
if __name__=="__main__":unittest.main()
