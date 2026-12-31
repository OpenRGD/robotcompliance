#!/usr/bin/env python3
"""Read only selected, existing Console documentary records. No robot operation."""
import argparse
import hashlib
import json
import re
import stat
import zipfile
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler, Request

LIMIT=2*1024*1024
ARCHIVE_LIMIT=64*1024*1024
ID=re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")
DIGEST=re.compile(r"sha256:[0-9a-f]{64}")

def require(ok,code):
    if not ok: raise ValueError(code)

def sha(b):return "sha256:"+hashlib.sha256(b).hexdigest()

def pairs(rows):
    result={}
    for k,v in rows:
        require(k not in result,"DUPLICATE_KEY")
        result[k]=v
    return result

def decode(raw):
    require(type(raw) is bytes and 0<len(raw)<=LIMIT,"RESPONSE_LIMIT")
    return json.loads(raw.decode("utf-8","strict"),object_pairs_hook=pairs,
                      parse_constant=lambda x: require(False,"NONFINITE_NUMBER"))

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):return None

def reader(port):
    require(type(port) is int and port in (8088,8188),"UNSUPPORTED_LAB_PORT")
    opener=build_opener(ProxyHandler({}),NoRedirect())
    base="http://127.0.0.1:"+str(port)
    def get(path):
        # Only the existing documentary endpoints, never telemetry or mutation.
        require(path in ("/api/v1/status","/api/v1/robots") or
                re.fullmatch(r"/api/v1/robots/[a-z0-9][a-z0-9_-]{0,63}(/model)?",path),
                "UNSUPPORTED_ROUTE")
        req=Request(base+path,method="GET",headers={"Accept":"application/json"})
        with opener.open(req,timeout=10) as response:
            require(response.status==200,"HTTP_STATUS")
            data=response.read(LIMIT+1)
            decode(data)
            return data
    return get

def archive_bytes(path):
    if path is None:return None
    path=Path(path);s=path.lstat()
    require(stat.S_ISREG(s.st_mode) and not getattr(s,"st_file_attributes",0)&0x400
            and s.st_size<=ARCHIVE_LIMIT,"ARCHIVE_NOT_REGULAR_OR_TOO_LARGE")
    with path.open("rb") as f:raw=f.read(ARCHIVE_LIMIT+1)
    after=path.lstat()
    require(len(raw)==s.st_size and len(raw)<=ARCHIVE_LIMIT and
            (s.st_ino,s.st_size,s.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns),
            "ARCHIVE_CHANGED")
    return raw

def capture(get,*,robot_id=None,robot_name=None,profile=None):
    require((robot_id is None)!=(robot_name is None),"EXPLICIT_SELECTION_REQUIRED")
    status=decode(get("/api/v1/status"))
    require(type(status) is dict and status.get("api_version")=="console.v1","UNSUPPORTED_CONSOLE")
    robots=decode(get("/api/v1/robots"))
    require(type(robots) is list and all(type(r) is dict for r in robots),"INVALID_REGISTRY")
    # Name is only an explicit operator selector within this installation, not a
    # cross-system identity match. Ambiguity is never resolved automatically.
    matches=[r for r in robots if (r.get("id")==robot_id if robot_id is not None
                                  else r.get("name")==robot_name)]
    require(len(matches)==1,"EXISTING_ROBOT_NOT_UNIQUE")
    selected=matches[0];rid=selected.get("id")
    require(type(rid) is str and ID.fullmatch(rid),"INVALID_ROBOT_ID")
    require(selected.get("kind")=="physical","NOT_DECLARED_PHYSICAL_INSTANCE")
    path="/api/v1/robots/"+rid
    robot_raw=get(path);robot=decode(robot_raw)
    require(robot==selected,"REGISTRY_CHANGED_OR_INCONSISTENT")
    model_id=robot.get("rgd_model_id")
    model_raw=None;model=None
    if model_id is not None:
        require(type(model_id) is str and re.fullmatch(r"rgd-[0-9a-f]{20}",model_id),"UNSUPPORTED_MODEL_ID")
        model_raw=get(path+"/model");model=decode(model_raw)
        require(type(model) is dict and model.get("model_id")==model_id,"MODEL_BINDING_MISMATCH")
        digest=model.get("source_sha256")
        require(type(digest) is str and DIGEST.fullmatch(digest) and model_id=="rgd-"+digest[7:27],
                "MODEL_ARCHIVE_ID_MISMATCH")
        require(get(path+"/model")==model_raw,"MODEL_CHANGED")
    require(get(path)==robot_raw,"ROBOT_CHANGED")
    raw=archive_bytes(profile)
    if raw is not None:
        require(model is not None and sha(raw)==model["source_sha256"],"PROFILE_ARCHIVE_MISMATCH")
    files={"robot.json":robot_raw}
    if model_raw is not None:files["model.json"]=model_raw
    if raw is not None:files["profile.zip"]=raw
    receipt={"meaning":"LOCAL_CONSOLE_DOCUMENTARY_CAPTURE_ONLY","console_api":"console.v1",
             "console_version":status.get("console_version"),"robot_id":rid,
             "declared_kind":robot["kind"],"model_id":model_id,
             "model_state":"attached" if model is not None else "not_attached",
             "source_sha256":model.get("source_sha256") if model is not None else None,
             "profile_state":"matched_supplied_bytes" if raw is not None else "not_supplied",
             "files":[{"path":n,"sha256":sha(b),"bytes":len(b)} for n,b in sorted(files.items())],
             "authority":"not_evaluated","physical_verification":"not_executed"}
    return receipt,files

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port",type=int,required=True,choices=(8088,8188))
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--robot-id");g.add_argument("--robot-name")
    p.add_argument("--profile",type=Path);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    receipt,files=capture(reader(a.port),robot_id=a.robot_id,robot_name=a.robot_name,profile=a.profile)
    require(not a.out.exists(),"OUTPUT_EXISTS")
    with a.out.open("xb") as f,zipfile.ZipFile(f,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for name,raw in files.items():z.writestr(name,raw)
        z.writestr("receipt.json",json.dumps(receipt,sort_keys=True,separators=(",",":"),ensure_ascii=False))
    print(json.dumps({"state":"private_documentary_capture","robot_id":receipt["robot_id"],
                      "model_state":receipt["model_state"],"profile_state":receipt["profile_state"]}))

if __name__=="__main__":
    try:main()
    except (ValueError,OSError) as exc:raise SystemExit("HOLD: "+str(exc))
