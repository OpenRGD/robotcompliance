"""Narrow documentary projection over the graph's exact standards/OJ inputs."""
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOMAINS = {
    "risk": "Risk assessment", "industrial": "Industrial robotics",
    "service": "Service robotics", "interaction": "Human–robot interaction",
    "mobility": "Mobile robotics", "functional_safety": "Functional safety",
    "electrical": "Electrical safety", "cybersecurity": "Cybersecurity",
    "ai": "Artificial intelligence",
}
LIFECYCLE = {
    "published": "Published edition", "under_development": "Draft project",
    "under_publication": "Under publication", "issuer_reported": "Issuer announcement",
}
RELATION = {
    "exact_edition": "Exact edition reference",
    "partial_reference_set": "Partial reference set",
    "earlier_edition_same_family": "Earlier edition in family",
}
KINDS = {
    "standard": "International standard", "technical_specification": "Technical specification",
    "consolidated_standard": "Consolidated edition", "draft": "Project",
    "european_standard": "European standard",
}
SNAPSHOT = "2026-09-07"
MD = "2006/42/EC"
DECISION = "2023/1586"
MD_URL = "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A02023D1586-20260907"
MR_URL = "https://single-market-economy.ec.europa.eu/single-market/goods/european-standards/harmonised-standards/machinery-mr_en"
ALLOWED_HOSTS = {"www.iso.org", "webstore.iec.ch", "www.cencenelec.eu", "eur-lex.europa.eu", "single-market-economy.ec.europa.eu"}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()

def safe_url(url):
    p = urlsplit(url)
    require(p.scheme == "https" and p.netloc in ALLOWED_HOSTS and not p.fragment, "unapproved source URL")
    return url

def read_pinned(root, pin):
    raw = (root / pin["path"]).read_bytes()
    require(git_blob(raw) == pin["git_blob"], "source blob drift")
    return json.loads(raw)

def manifest():
    return json.loads((HERE / "selection.json").read_text(encoding="utf-8"))

def project(root=ROOT, selection=None):
    s = manifest() if selection is None else selection
    require(s["version"] == "rc-008a-documentary-preview-v1" and s["admission"] == "PREVIEW_ONLY", "preview only")
    require(s["observed_on"] == "2026-12-18", "observation date")
    pins = s["inputs"]
    graph = json.loads((root / "research/knowledge/RC-005A/inputs.json").read_text(encoding="utf-8"))["inputs"]
    require(pins["registry"] == graph["standards"] and pins["oj"] == graph["oj"], "graph input mismatch")
    registry = read_pinned(root, pins["registry"])
    oj = read_pinned(root, pins["oj"])
    require(registry["frozen_claim_count"] == 91 and oj["mr_transition"]["official_decision_identifier"] is None and oj["mr_transition"]["actual_oj_publication_date"] is None, "research baseline or MR event changed: review required")
    require(oj["mr_transition"]["state"] == "AWAIT_AUTHENTIC_OJ", "MR intake required")
    records = {r["id"]: r for r in registry["records"]}
    citations = {r["id"]: r for r in oj["citations"]}
    sources = {r["id"]: r for r in oj["sources"]}
    new = oj["new_standard_candidate"]
    require(new["id"] == "RC-STD-035" and new["status"] == "PUBLISHED_REPORTED_BY_ISSUER", "issuer observation mismatch")
    records[new["id"]] = {
        "designation": new["designation"], "domain": "cybersecurity",
        "publication_status": "issuer_reported", "document_kind": new["document_kind"],
        "source": {"url": sources["OJ-S09"]["url"], "authority": new["issuer"], "observed_on": new["observed_on"]},
        "publication_month": None,
    }
    output, ids, slugs, seen_oj = [], set(), set(), set()
    for item in s["records"]:
        require(set(item) == {"id", "designation", "topic", "oj_ids"}, "selection fields")
        key = item["id"]
        require(key in records and key not in ids, "unknown or duplicate edition")
        ids.add(key)
        record = records[key]
        require(item["designation"] == record["designation"], "designation mismatch")
        slug = re.sub(r"[^a-z0-9]+", "-", record["designation"].lower()).strip("-")
        require(slug and slug not in slugs, "duplicate anchor")
        slugs.add(slug)
        refs = []
        for rid in item["oj_ids"]:
            require(rid in citations and rid not in seen_oj, "unknown or duplicate OJ observation")
            seen_oj.add(rid)
            row = citations[rid]
            require(row["registry_standard_id"] == key and row["legal_act"] == MD and row["decision"] == DECISION and row["snapshot_date"] == SNAPSHOT, "wrong edition, act or snapshot")
            require(row["relationship"] in RELATION and row["listing_observation"] == "PRESENT_IN_REVIEWED_OJ_EXCERPT", "unsupported OJ row")
            require(record["publication_status"] == "published", "project cannot inherit OJ references")
            refs.append({"reference": row["reference_set"], "relationship": row["relationship"], "locator": row["locator"]})
        relationships = {r["relationship"] for r in refs}
        evidence = "exact" if "exact_edition" in relationships else "partial" if "partial_reference_set" in relationships else "not_included"
        publisher_url = record["source"]["url"]
        if key == "RC-STD-001":
            require(publisher_url == "https://www.iso.org/standard/12100", "ISO 12100 legacy URL drift")
            publisher_url = "https://www.iso.org/standard/51528.html"
        output.append({
            "slug": slug, "designation": record["designation"], "topic": item["topic"],
            "domain": record["domain"], "lifecycle": record["publication_status"],
            "kind": record["document_kind"], "issuer": record["source"]["authority"],
            "publisher_url": safe_url(publisher_url), "observed_on": record["source"]["observed_on"],
            "publication_month": record["publication_month"], "md_evidence": evidence, "references": refs,
        })
    require(bool(output), "empty selection")
    require(all(r["domain"] in DOMAINS and r["lifecycle"] in LIFECYCLE and r["kind"] in KINDS for r in output), "unsupported metadata")
    return output
