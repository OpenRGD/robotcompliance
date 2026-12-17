import copy
import unittest
from monitor import (HERE, SourceError, SameHostRedirect, checked_url, classify, digest, load,
                     observe, run, state_check, validate_config)
import urllib.request

C=validate_config(load(HERE/"sources.json"))
HTML=C["sources"][1]
FEED=C["sources"][0]
T1="2026-12-17T22:00:00+00:00"
T2="2026-12-18T22:00:00+00:00"
def page(text, tags=""):
    return (("<html><body><main>"+text+" "+("Reference research context. "*12)+tags+"</main></body></html>").encode(),"text/html","utf-8")
def valid_html(src,extra=""):
    return page(" ".join(src["required_markers"])+" "+extra)
def feed(entries):
    content="".join("<item><guid>"+i+"</guid><title>"+title+"</title></item>" for i,title in entries)
    return (("<rss version='2.0'><channel>"+content+"</channel></rss>").encode(),"application/rss+xml","utf-8")
def obs(src,payload,when=T1):
    return observe(src,payload,C["feed_keywords"],when)
def fake(src):
    return feed([("id1","Machinery harmonised standards")]) if src["kind"]=="rss" else valid_html(src)
class MonitorTests(unittest.TestCase):
    def test_config(self):
        self.assertEqual(len(C["sources"]),10)
    def test_baseline(self):
        self.assertEqual(classify(None,obs(HTML,valid_html(HTML)))[0],"BASELINE_OBSERVED")
    def test_unchanged(self):
        a=obs(HTML,valid_html(HTML));self.assertEqual(classify(a,a)[0],"UNCHANGED_OBSERVATION")
    def test_markup_change(self):
        x=valid_html(HTML)
        a=obs(HTML,x);b=obs(HTML,(x[0].replace(b"<main>",b"<main class='layout2'>"),x[1],x[2]))
        self.assertEqual(classify(a,b)[0],"REPRESENTATION_CHANGED")
    def test_scripts_ignored(self):
        a=obs(HTML,page("2023/1230 harmonised standards","<script>old</script>"))
        b=obs(HTML,page("2023/1230 harmonised standards","<script>new</script>"))
        self.assertEqual(classify(a,b)[0],"REPRESENTATION_CHANGED")
    def test_date_change(self):
        a=obs(HTML,valid_html(HTML,"31 December 2026"));b=obs(HTML,valid_html(HTML,"1 January 2027"))
        self.assertEqual(classify(a,b)[0],"CONTENT_CHANGE_CANDIDATE")
    def test_reference_change(self):
        a=obs(HTML,page("2023/1230 harmonised standards","<a href='https://eur-lex.europa.eu/eli/dec_impl/2026/2015/oj'>reference</a>"))
        b=obs(HTML,page("2023/1230 harmonised standards","<a href='https://eur-lex.europa.eu/eli/dec_impl/2026/9999/oj'>reference</a>"))
        self.assertEqual(classify(a,b)[0],"CONTENT_CHANGE_CANDIDATE")
    def test_missing_markers(self):
        with self.assertRaisesRegex(SourceError,"CONTENT_MARKERS_MISSING"):obs(HTML,page("wrong content"))
    def test_challenge(self):
        with self.assertRaisesRegex(SourceError,"ACCESS_CHALLENGE"):obs(HTML,valid_html(HTML,"Access denied"))
    def test_mime(self):
        with self.assertRaisesRegex(SourceError,"MIME_MISMATCH"):obs(HTML,(b"payload","application/pdf","utf-8"))
    def test_size(self):
        with self.assertRaisesRegex(SourceError,"RESPONSE_SIZE"):obs(HTML,(b"x"*(4*1024*1024+1),"text/html","utf-8"))
    def test_decode(self):
        with self.assertRaisesRegex(SourceError,"HTML_PARSE"):obs(HTML,(b"\xff","text/html","utf-8"))
    def test_url(self):
        self.assertEqual(checked_url(HTML["url"]).hostname,"single-market-economy.ec.europa.eu")
        for u in ["http://www.iso.org/a","https://www.iso.org.evil.test/a","https://user@www.iso.org/a","file:///tmp/x","https://www.iso.org:81/a"]:
            with self.subTest(u=u),self.assertRaises(SourceError):checked_url(u)
    def test_redirect(self):
        with self.assertRaises(SourceError):SameHostRedirect().redirect_request(urllib.request.Request(HTML["url"]),None,302,"",{},"https://www.iso.org/a")
    def test_feed_order(self):
        a=obs(FEED,feed([("a","Machinery"),("b","Unrelated")]))
        b=obs(FEED,feed([("b","Unrelated"),("a","Machinery")]))
        self.assertEqual(classify(a,b)[0],"REPRESENTATION_CHANGED")
    def test_feed_add_change_exit(self):
        a=obs(FEED,feed([("a","Machinery old"),("b","Unrelated")]))
        b=obs(FEED,feed([("a","Machinery updated"),("c","Robot act")]))
        status,d=classify(a,b)
        self.assertEqual((status,d["added"],d["updated"],d["window_exit"],d["relevant_new_or_changed"]),("FEED_CHANGE_CANDIDATE",1,1,1,2))
    def test_feed_duplicate(self):
        with self.assertRaisesRegex(SourceError,"FEED_DUPLICATE_ID"):obs(FEED,feed([("a","One"),("a","Two")]))
    def test_feed_empty(self):
        with self.assertRaisesRegex(SourceError,"FEED_EMPTY_OR_LIMIT"):obs(FEED,feed([]))
    def test_feed_dtd(self):
        with self.assertRaisesRegex(SourceError,"XML_DTD_REJECTED"):obs(FEED,(b'<!DOCTYPE rss [<!ENTITY x "x">]><rss/>',"application/xml","utf-8"))
    def test_feed_parse(self):
        with self.assertRaisesRegex(SourceError,"FEED_PARSE"):obs(FEED,(b"<rss","application/xml","utf-8"))
    def test_feed_root(self):
        with self.assertRaisesRegex(SourceError,"FEED_ROOT"):obs(FEED,(b"<html/>","application/xml","utf-8"))
    def test_run_initial(self):
        s,r=run(C,1,T1,get=fake)
        self.assertEqual((len(s["last_good"]),r["outcome"],len(r["review_queue"])),(10,"OBSERVED_ALL",0))
        self.assertEqual(r["authority"]["editorial"],"HOLD")
    def test_preserve_last_good(self):
        old,_=run(C,1,T1,get=fake)
        def fail(src):
            if src["id"]==HTML["id"]:raise SourceError("HTTP_503")
            return fake(src)
        s,r=run(C,2,T2,old,1,get=fail)
        self.assertEqual(s["last_good"][HTML["id"]],old["last_good"][HTML["id"]])
        self.assertEqual(r["outcome"],"PARTIAL_SOURCE_ACCESS")
        self.assertEqual(r["results"][1]["status"],"SOURCE_ERROR")
        self.assertIsNone(r["results"][1]["observed_fingerprint"])
    def test_all_unavailable(self):
        def fail(src):raise SourceError("NETWORK_ERROR")
        s,r=run(C,1,T1,get=fail)
        self.assertEqual((r["outcome"],len(s["last_good"]),len(r["review_queue"])),("NO_VALID_OBSERVATION",0,10))
    def test_feed_window_not_withdrawal(self):
        old,_=run(C,1,T1,get=fake)
        def new(src):
            return feed([("different","Unrelated news")]) if src["kind"]=="rss" else fake(src)
        _,r=run(C,2,T2,old,1,get=new)
        self.assertEqual(r["results"][0]["details"]["window_exit"],1)
        self.assertEqual(r["review_queue"],[])
    def test_new_relevant_feed(self):
        old,_=run(C,1,T1,get=fake)
        def new(src):
            return feed([("id1","Machinery harmonised standards"),("id2","Regulation 2023/1230")]) if src["kind"]=="rss" else fake(src)
        _,r=run(C,2,T2,old,1,get=new)
        self.assertEqual(r["review_queue"][0]["type"],"FEED_CHANGE_CANDIDATE")
        self.assertEqual(r["review_queue"][0]["publication"],"HOLD")
    def test_missing_previous(self):
        with self.assertRaisesRegex(ValueError,"previous state required"):run(C,2,T2,None,1,get=fake)
    def test_wrong_run(self):
        s,_=run(C,1,T1,get=fake)
        with self.assertRaisesRegex(ValueError,"state origin"):run(C,3,T2,s,2,get=fake)
    def test_config_change(self):
        s,_=run(C,1,T1,get=fake);c=copy.deepcopy(C);c["sources"][1]["priority"]="P1"
        with self.assertRaisesRegex(ValueError,"state profile/time"):run(c,2,T2,s,1,get=fake)
    def test_state_tamper(self):
        s,_=run(C,1,T1,get=fake);s["last_good"][FEED["id"]]["fingerprint"]="0"*64
        with self.assertRaisesRegex(ValueError,"feed state fingerprint"):state_check(s,C,1)
    def test_time_reversal(self):
        s,_=run(C,1,T2,get=fake)
        with self.assertRaisesRegex(ValueError,"non-monotonic run"):run(C,2,T1,s,1,get=fake)
    def test_due_never_legal_effect(self):
        _,r=run(C,1,"2027-01-01T00:00:00+00:00",get=fake)
        self.assertEqual(r["event_watch"]["state"],"DUE_REVIEW_NOT_PROOF_OF_PUBLICATION")
        self.assertIsNone(r["event_watch"]["actual_oj_publication"])
        self.assertIsNone(r["event_watch"]["official_decision_id"])
        self.assertEqual(r["authority"]["legal_effect"],"NOT_DETERMINED")
if __name__=="__main__":
    unittest.main()
