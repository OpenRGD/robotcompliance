#!/usr/bin/env python3
"""Read-only public-source monitor. Detections are review candidates, never law."""
from argparse import ArgumentParser
from datetime import datetime, timezone, date
from hashlib import sha256, sha1
from html.parser import HTMLParser
from pathlib import Path
import copy
import json
import re
import ssl
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REPO = "OpenRGD/robotcompliance"
MAX_BYTES = 4 * 1024 * 1024
MAX_ITEMS = 500
HOSTS = {"eur-lex.europa.eu", "single-market-economy.ec.europa.eu",
         "www.iso.org", "www.cencenelec.eu"}
HEX = re.compile(r"[0-9a-f]{64}")
CELEX = re.compile(r"\b[0-9][0-9]{4}[A-Z]{1,2}[0-9]{4}(?:R\([0-9]{2}\)|-[0-9]{8})?\b")
ELI = re.compile(r"/eli/[A-Za-z0-9/._-]{1,180}")
AUTHORITY = {"editorial": "HOLD", "legal_effect": "NOT_DETERMINED",
             "product_conformity": "NOT_ASSESSED", "physical_operation": "NOT_AUTHORISED"}
class SourceError(ValueError):
    pass

def require(ok, message):
    if not ok:
        raise ValueError(message)

def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")

def digest(value):
    return sha256(canonical(value)).hexdigest()

def norm(text):
    return " ".join(unicodedata.normalize("NFC", text or "").split())

def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def time_ok(value):
    try:
        dt = datetime.fromisoformat(value)
        return dt.tzinfo is not None and dt.utcoffset().total_seconds() == 0
    except (TypeError, ValueError, AttributeError):
        return False

def load(path):
    def pairs(xs):
        result = {}
        for k, v in xs:
            if k in result:
                raise ValueError("duplicate JSON key")
            result[k] = v
        return result
    raw = Path(path).read_bytes()
    require(len(raw) <= MAX_BYTES, "state/config too large")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs)

def git_blob(path):
    raw = Path(path).read_bytes()
    return sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()

def checked_url(url, host=None):
    try:
        p = urllib.parse.urlsplit(url)
        if p.scheme != "https" or p.hostname not in HOSTS or p.username or p.password or p.port not in (None, 443) or p.fragment or (host and p.hostname != host):
            raise SourceError("URL_POLICY")
        return p
    except (ValueError, TypeError):
        raise SourceError("URL_POLICY") from None

def validate_config(c):
    require(c["version"] == 1 and c["normalization_profile"] == "rc-monitor-v1", "config profile")
    require(c["baseline_commit"] == "c49323872476c37b50e6e21bb4b7573cd31333e6", "baseline commit")
    op = ROOT / "research/standards/RC-003B/oj-evidence.json"
    require(c["oj_baseline_blob"] == git_blob(op) == "f228e8d9d72eb5e893749de0ea93d9e76d2c053d", "OJ baseline")
    o = load(op)
    q = load(ROOT / "research/review/claim-index.json")
    r = load(ROOT / "research/standards/RC-003A/standards-registry.json")
    ci = {x["id"] for x in q["records"]}
    si = {x["id"] for x in r["records"]} | {o["new_standard_candidate"]["id"]}
    oi = {x["id"] for x in o["sources"]}
    src = c["sources"]
    require([x["id"] for x in src] == [f"RC-MON-{i:02}" for i in range(1,11)], "source IDs")
    require(len({x["url"] for x in src}) == 10, "duplicate URL")
    require(sum(x["kind"] == "rss" for x in src) == 1, "feed scope")
    for s in src:
        checked_url(s["url"])
        require(s["kind"] in {"html", "rss"} and s["priority"] in {"P0","P1"}, "source kind")
        require(s["kind"] != "html" or bool(s["required_markers"]), "missing HTML markers")
        require(set(s["claim_refs"]) <= ci and set(s["standard_refs"]) <= si and set(s["oj_source_refs"]) <= oi, "reference scope")
    e = c["expected_event"]
    require(e["date"] == o["mr_transition"]["expected_oj_publication"] and e["state"] == "AWAIT_AUTHENTIC_OJ", "event is an announcement only")
    require(set(e["source_refs"]) <= {x["id"] for x in src}, "event sources")
    require(q["approved_count"] == 0 and all(x["publication_state"] == "HOLD" for x in q["records"]), "historical HOLD")
    return c

class SameHostRedirect(urllib.request.HTTPRedirectHandler):
    max_redirections = 3
    max_repeats = 1
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        checked_url(newurl, checked_url(req.full_url).hostname)
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def fetch(source):
    host = checked_url(source["url"]).hostname
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), SameHostRedirect(),
                                         urllib.request.HTTPSHandler(context=ssl.create_default_context()))
    request = urllib.request.Request(source["url"], headers={
        "User-Agent": "OpenRGD-RobotCompliance/0.1 (public regulatory metadata monitor)",
        "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml" if source["kind"] == "rss" else "text/html, application/xhtml+xml",
        "Accept-Encoding": "identity", "Accept-Language": "en"
    }, method="GET")
    try:
        with opener.open(request, timeout=15) as resp:
            checked_url(resp.geturl(), host)
            if resp.status != 200:
                raise SourceError("HTTP_NOT_200")
            if resp.headers.get("Content-Encoding","identity").lower() != "identity":
                raise SourceError("ENCODING_UNSUPPORTED")
            length = resp.headers.get("Content-Length")
            if length and (not length.isdecimal() or int(length) > MAX_BYTES):
                raise SourceError("RESPONSE_SIZE")
            body = resp.read(MAX_BYTES+1)
            if not body or len(body) > MAX_BYTES:
                raise SourceError("RESPONSE_SIZE")
            return body, resp.headers.get_content_type(), resp.headers.get_content_charset() or "utf-8"
    except SourceError:
        raise
    except urllib.error.HTTPError as ex:
        raise SourceError(f"HTTP_{ex.code}") from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise SourceError("NETWORK_ERROR") from None

def signals(text):
    text = urllib.parse.unquote(text)
    return sorted(set(CELEX.findall(text.upper())) | set(ELI.findall(text)))[:1000]

class VisibleHTML(HTMLParser):
    SKIP = {"script","style","noscript","template","svg","nav","footer","header","form"}
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip = []
        self.parts = []
        self.links = []
    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip.append(tag)
            return
        if not self.skip and tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(href[:2048])
    def handle_endtag(self, tag):
        if self.skip and tag == self.skip[-1]:
            self.skip.pop()
    def handle_startendtag(self, tag, attrs):
        if tag not in self.SKIP:
            self.handle_starttag(tag, attrs)
    def handle_data(self, text):
        if not self.skip:
            self.parts.append(text)

def html_view(source, body, mime, charset):
    if mime not in {"text/html","application/xhtml+xml"}:
        raise SourceError("MIME_MISMATCH")
    try:
        text = body.decode(charset, errors="strict")
        p = VisibleHTML()
        p.feed(text)
        p.close()
    except (LookupError, UnicodeError, ValueError):
        raise SourceError("HTML_PARSE") from None
    v = norm(" ".join(p.parts))
    folded = v.casefold()
    if len(v) < 160 or any(m.casefold() not in folded for m in source["required_markers"]):
        raise SourceError("CONTENT_MARKERS_MISSING")
    if any(x in folded[:1000] for x in ("access denied", "just a moment", "verify you are human", "request blocked", "enable javascript to continue", "checking your browser")):
        raise SourceError("ACCESS_CHALLENGE")
    refs = set(signals(v))
    # Preserve only official-reference identifiers and public document download paths.
    # No discovered hyperlink is fetched or passed to a shell.
    for href in p.links:
        try:
            u = urllib.parse.urlsplit(urllib.parse.urljoin(source["url"], href))
            if u.hostname in HOSTS | {"data.europa.eu"} and u.scheme in {"http","https"} and not u.username and not u.password:
                refs.update(signals(u.path + "?" + u.query))
                if u.hostname == "single-market-economy.ec.europa.eu" and re.fullmatch(r"/document/download/[a-zA-Z0-9_-]{1,100}", u.path):
                    refs.add(u.path)
        except ValueError:
            continue
    refs = sorted(refs)[:1000]
    return {"fingerprint": digest({"visible":v,"references":refs}), "references":refs,
            "visible_chars":len(v), "items":None}

def local_name(tag):
    return tag.rsplit("}",1)[-1]

def rss_view(source, body, mime, charset, keywords):
    if mime not in {"application/rss+xml","application/atom+xml","application/xml","text/xml","application/rdf+xml"}:
        raise SourceError("MIME_MISMATCH")
    try:
        raw = body.decode("utf-8-sig", errors="strict")
        if "<!DOCTYPE" in raw.upper() or "<!ENTITY" in raw.upper():
            raise SourceError("XML_DTD_REJECTED")
        root = ET.fromstring(raw)
    except SourceError:
        raise
    except (ET.ParseError, UnicodeError, RecursionError):
        raise SourceError("FEED_PARSE") from None
    kind = local_name(root.tag)
    if kind == "rss":
        channel = next((x for x in root if local_name(x.tag) == "channel"), None)
        entries = [] if channel is None else [x for x in channel if local_name(x.tag) == "item"]
    elif kind == "feed":
        entries = [x for x in root if local_name(x.tag) == "entry"]
    elif kind == "RDF":
        entries = [x for x in root if local_name(x.tag) == "item"]
    else:
        raise SourceError("FEED_ROOT")
    if not 0 < len(entries) <= MAX_ITEMS:
        raise SourceError("FEED_EMPTY_OR_LIMIT")
    items = {}
    refs = set()
    for entry in entries:
        fields = {}
        links = []
        for child in entry:
            key = local_name(child.tag)
            if key == "link":
                links.append(norm(child.attrib.get("href") or "".join(child.itertext())))
            elif key in {"guid","id","title","pubDate","published","updated","description","summary"}:
                fields[key] = norm(" ".join(child.itertext()))
        stable = fields.get("guid") or fields.get("id") or next((x for x in sorted(links) if x), "")
        if not stable or not fields.get("title"):
            raise SourceError("FEED_ITEM_ID_OR_TITLE")
        k = digest(stable)
        if k in items:
            raise SourceError("FEED_DUPLICATE_ID")
        joined = " ".join([*fields.values(), *links])
        rr = signals(joined)
        refs.update(rr)
        relevant = any(x.casefold() in joined.casefold() for x in keywords)
        items[k] = {"fingerprint":digest({"fields":fields,"links":sorted(links)}),
                    "relevant":relevant,"references":rr}
    return {"fingerprint":digest(items),"references":sorted(refs)[:1000],
            "visible_chars":None,"items":items}

def observe(source, payload, keywords, when):
    body,mime,charset = payload
    if not isinstance(body,bytes) or not 0 < len(body) <= MAX_BYTES:
        raise SourceError("RESPONSE_SIZE")
    view = rss_view(source,body,mime,charset,keywords) if source["kind"] == "rss" else html_view(source,body,mime,charset)
    return {"source_id":source["id"],"observed_at":when,"raw_sha256":sha256(body).hexdigest(), **view}

def state_check(state, config, run_id):
    require(set(state) == {"version","repository","run_id","previous_run_id","config_sha256","checked_at","last_good"}, "state keys")
    require(state["version"] == 1 and state["repository"] == REPO and state["run_id"] == run_id and type(run_id) is int and run_id > 0, "state origin")
    require(state["config_sha256"] == digest(config) and time_ok(state["checked_at"]), "state profile/time")
    require(state["previous_run_id"] is None or (type(state["previous_run_id"]) is int and 0 < state["previous_run_id"] < run_id), "state lineage")
    sources = {x["id"]:x for x in config["sources"]}
    require(set(state["last_good"]) <= set(sources), "state source IDs")
    for k,v in state["last_good"].items():
        require(set(v) == {"source_id","observed_at","raw_sha256","fingerprint","references","visible_chars","items"}, "snapshot keys")
        require(v["source_id"] == k and time_ok(v["observed_at"]) and datetime.fromisoformat(v["observed_at"]) <= datetime.fromisoformat(state["checked_at"]), "snapshot provenance")
        require(all(isinstance(v[x],str) and HEX.fullmatch(v[x]) for x in ("raw_sha256","fingerprint")), "snapshot digest")
        require(isinstance(v["references"],list) and len(v["references"]) <= 1000 and all(isinstance(x,str) and len(x)<=2048 for x in v["references"]), "snapshot refs")
        if sources[k]["kind"] == "rss":
            require(v["visible_chars"] is None and isinstance(v["items"],dict) and 0 < len(v["items"]) <= MAX_ITEMS, "feed state")
            require(all(HEX.fullmatch(i) and set(item)=={"fingerprint","relevant","references"} and HEX.fullmatch(item["fingerprint"]) and type(item["relevant"]) is bool and isinstance(item["references"],list) and len(item["references"])<=1000 and all(isinstance(ref,str) and len(ref)<=2048 for ref in item["references"]) for i,item in v["items"].items()),"feed state items")
            require(digest(v["items"]) == v["fingerprint"], "feed state fingerprint")
        else:
            require(v["items"] is None and type(v["visible_chars"]) is int and v["visible_chars"] >= 160, "html state")
    return state

def classify(old,new):
    if old is None:
        return "BASELINE_OBSERVED", {}
    if old["fingerprint"] == new["fingerprint"]:
        return ("UNCHANGED_OBSERVATION" if old["raw_sha256"] == new["raw_sha256"] else "REPRESENTATION_CHANGED"), {}
    details = {"new_reference_count":len(set(new["references"])-set(old["references"])),
               "missing_reference_count":len(set(old["references"])-set(new["references"]))}
    if new["items"] is not None:
        a,b = old["items"],new["items"]
        added = set(b)-set(a)
        changed = {k for k in set(a)&set(b) if a[k]!=b[k]}
        relevant = sorted(k for k in added|changed if b[k]["relevant"])
        details.update({"added":len(added),"updated":len(changed),"window_exit":len(set(a)-set(b)),
                        "relevant_new_or_changed":len(relevant),
                        "candidate_refs":sorted({ref for k in relevant for ref in b[k]["references"]})[:1000]})
        return "FEED_CHANGE_CANDIDATE",details
    return "CONTENT_CHANGE_CANDIDATE",details

def run(config, run_id, when, previous=None, previous_run_id=None, get=fetch):
    require(type(run_id) is int and run_id > 0 and time_ok(when), "run identity/time")
    require((previous is None) == (previous_run_id is None), "previous state required")
    if previous is not None:
        state_check(previous,config,previous_run_id)
        require(previous_run_id < run_id and datetime.fromisoformat(previous["checked_at"]) <= datetime.fromisoformat(when), "non-monotonic run")
    last = copy.deepcopy(previous["last_good"]) if previous else {}
    results=[]
    queue=[]
    for src in config["sources"]:
        k=src["id"]
        old=last.get(k)
        try:
            now=observe(src,get(src),config["feed_keywords"],when)
            status, details=classify(old,now)
            last[k]=now
            err=None
        except SourceError as ex:
            now=None
            status,details,err="SOURCE_ERROR",{},str(ex)
        entry={"source_id":k,"status":status,"error":err,"last_good_at":last[k]["observed_at"] if k in last else None,
               "previous_fingerprint":old["fingerprint"] if old else None,"observed_fingerprint":now["fingerprint"] if now else None,
               "details":details,"claim_refs":src["claim_refs"],"standard_refs":src["standard_refs"],"priority":src["priority"]}
        results.append(entry)
        if status in {"CONTENT_CHANGE_CANDIDATE","SOURCE_ERROR"} or (status=="FEED_CHANGE_CANDIDATE" and details["relevant_new_or_changed"]>0):
            queue.append({"event_id":digest([k,status,entry["previous_fingerprint"],entry["observed_fingerprint"],err]),
                          "source_id":k,"type":status,"priority":src["priority"],"state":"REVIEW_REQUIRED", "publication":"HOLD"})
    event=config["expected_event"]
    due=date.fromisoformat(when[:10]) >= date.fromisoformat(event["date"])
    watch={"id":event["id"],"announced_date":event["date"],"state":"DUE_REVIEW_NOT_PROOF_OF_PUBLICATION" if due else "AWAIT_ANNOUNCED_EVENT",
           "actual_oj_publication":None,"official_decision_id":None}
    if due:
        queue.append({"event_id":digest([event["id"],event["date"]]),"source_id":None,"type":watch["state"],"priority":"P0","state":"REVIEW_REQUIRED","publication":"HOLD"})
    good=sum(x["status"]!="SOURCE_ERROR" for x in results)
    state={"version":1,"repository":REPO,"run_id":run_id,"previous_run_id":previous_run_id,
           "config_sha256":digest(config),"checked_at":when,"last_good":last}
    state_check(state,config,run_id)
    report={"version":1,"run_id":run_id,"previous_run_id":previous_run_id,"checked_at":when,
            "config_sha256":digest(config),"outcome":"OBSERVED_ALL" if good==len(results) else "PARTIAL_SOURCE_ACCESS" if good else "NO_VALID_OBSERVATION",
            "successful_observations":good,"source_count":len(results),"results":results,"review_queue":queue,"event_watch":watch,"authority":AUTHORITY.copy()}
    return state,report

def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--run-id",required=True,type=int)
    p.add_argument("--previous",type=Path)
    p.add_argument("--previous-run-id",type=int)
    args=p.parse_args()
    c=validate_config(load(HERE/"sources.json"))
    previous=load(args.previous) if args.previous is not None else None
    state,report=run(c,args.run_id,utc_now(),previous,args.previous_run_id)
    args.out.mkdir(parents=True,exist_ok=False)
    for name,value in [("state.json",state),("report.json",report)]:
        (args.out/name).write_text(json.dumps(value,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("RC-MONITOR",report["outcome"],"sources",f'{report["successful_observations"]}/{report["source_count"]}',"review",len(report["review_queue"]))
    for x in report["results"]:
        print(x["source_id"],x["status"],x["error"] or "-")
    print("MR_OJ",report["event_watch"]["state"],"actual_publication=UNKNOWN")
if __name__=="__main__":
    main()
