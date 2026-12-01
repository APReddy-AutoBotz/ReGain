"""Inspect tracked release bytes, public links and installed wheel metadata; never print matching secrets."""
import collections
import gzip
import hashlib
import importlib.metadata as metadata
import io
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
import subprocess
from urllib.parse import unquote, urlsplit
from urllib.request import Request, urlopen
import zipfile

root = Path.cwd()
revision = subprocess.check_output(["git","rev-parse","HEAD"], text=True).strip()
entries = subprocess.check_output(["git","ls-tree","-rlz", revision]).split(b"\x00")[:-1]
files = {}
for entry in entries:
    meta,name = entry.split(b"\t",1)
    mode,kind,oid,size = meta.split()
    assert kind == b"blob" and mode in (b"100644", b"100755")
    files[name.decode()] = (oid.decode(),int(size))
def fetch(url, json_data=False):
    with urlopen(Request(url,headers={"User-Agent":"ReGain-G5-release-review"}),timeout=25) as response:
        body=response.read()
        return json.loads(body) if json_data else body
def sha(data):
    return hashlib.sha256(data).hexdigest()
def emit(name, value):
    (root/"runs/g5"/name).write_text(json.dumps(value,indent=2)+"\n",encoding="utf-8")

issues=[]
links=set()
archives={}
types=collections.Counter()
checked=0
patterns = re.compile(rb"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----|\b(?:ghp_|github_pat_|sk-proj-|AKIA)[A-Za-z0-9_\-]{16,}")
denied = re.compile(r"(?:^|/)(?:\.venv|private|qnx-sdk|qnx-images|\.ssh|\.aws)(?:/|$)|(?:^|/)(?:\.env(?:\..+)?|id_(?:rsa|ed25519)|credentials)$|\.(?:vhdx?|qcow2|iso|ova|vmdk|img|key|pem|exe|dll|so|o|a|whl)$",re.I)
def inspect(name, data):
    global checked
    checked += 1
    if denied.search(name) or data.startswith((b"\x7fELF",b"MZ",b"QFI\xfb",b"vhdxfile")):
        issues.append([name,"unexpected private/dependency/binary path or signature"])
    if patterns.search(data):
        issues.append([name,"private key or known token signature"])
    if name.endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            archives[name]=z.namelist()
            for member in z.infolist():
                inspect(name+"/"+member.filename,z.read(member))
    elif name.endswith(".gz"):
        uncompressed=gzip.decompress(data)
        archives[name]={"expanded_bytes":len(uncompressed)}
        inspect(name[:-3],uncompressed)
    elif name.endswith(".md"):
        doc=data.decode("utf-8")
        for target in re.findall(r"\[[^\]\n]*\]\(([^)\s]+)\)",doc):
            u=urlsplit(target)
            if u.scheme or u.netloc or not u.path: continue
            rel=posixpath.normpath(posixpath.join(posixpath.dirname(name),unquote(u.path)))
            links.add((name,rel))
blob = subprocess.Popen(["git","cat-file","--batch"],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
try:
    for name,(oid,n) in files.items():
        blob.stdin.write((oid+"\n").encode());blob.stdin.flush()
        head=blob.stdout.readline().split()
        assert head[0].decode()==oid and int(head[2])==n
        data=blob.stdout.read(n)
        assert len(data)==n and blob.stdout.read(1)==b"\n"
        types[PurePosixPath(name).suffix.lower() or "(no extension)"]+=1
        inspect(name,data)
finally:
    blob.stdin.close()
    blob.wait()
unresolved=sorted([a,b] for a,b in links if b not in files and not any(k.startswith(b.rstrip("/")+"/") for k in files))
emit("inventory.json",{"revision":revision,"tracked_files":len(files),"tracked_bytes":sum(n for _,n in files.values()),
     "file_extensions":dict(types),"objects_including_expanded_members":checked,"archive_contents":archives,
     "link_targets_checked":len(links),"unresolved_relative_links":unresolved,"restricted_path_magic_or_token_findings":issues,
     "scope":"Candidate Git tree including expanded ZIP and gzip evidence. Content signatures and path inventory supplemented by manual provenance and claims review."})
report=json.loads((root/"runs/g5/deps.json").read_bytes())
wheels=[]
for entry in report["install"]:
    dist=metadata.distribution(entry["metadata"]["name"])
    wheelurl=entry["download_info"]["url"]
    assert urlsplit(wheelurl).hostname=="files.pythonhosted.org"
    wheels.append({"distribution":dist.metadata["Name"],"version":dist.version,
        "wheel":unquote(urlsplit(wheelurl).path.split("/")[-1]),"sha256":entry["download_info"]["archive_info"]["hashes"]["sha256"],
        "license_expression":dist.metadata.get("License-Expression"),"license_label":(dist.metadata.get("License") or "").splitlines()[:1],
        "license_classifiers":[s for s in (dist.metadata.get_all("Classifier") or []) if s.startswith("License ::")],
        "license_files":[str(v).replace("\\","/") for v in (dist.files or ()) if ".dist-info/" in str(v).replace("\\","/") and any(k in str(v).lower() for k in ("license","copying","notice"))]})
emit("wheels.json",{"source":"PyPI, clean project-only environment, wheel hashes from pip installation report","wheels":wheels})
api="https://api.github.com/repos/APReddy-AutoBotz/ReGain"
model="https://raw.githubusercontent.com/google-deepmind/dm_control/3831fa523c160fe653d83a829d0a0c59715f5725/"
repo=fetch(api,True); head=fetch(api+"/commits/"+revision,True)
public={"anonymous_repository":repo["visibility"],"license":repo["license"]["spdx_id"],"default_branch":repo["default_branch"],"candidate_sha":head["sha"],"upstream_model":{}}
for name in ("LICENSE","walker.xml","common/materials.xml","common/visual.xml","common/skybox.xml"):
    local="sim/third_party/dm_control/"+name
    url=model+("" if name=="LICENSE" else "dm_control/suite/")+name
    upstream=fetch(url)
    content=subprocess.check_output(["git","show",revision+":"+local])
    public["upstream_model"][name]={"source":url,"sha256":sha(upstream),"git_blob_matches":upstream==content,"checkout_matches":upstream==(root/local).read_bytes()}
    assert content == upstream == (root/local).read_bytes()
for name in ("README.md","LICENSE","regain.cmd","evidence/g3/20261129-native/report.md","evidence/g4/20261129-workbench/report.md"):
    url=f"https://raw.githubusercontent.com/APReddy-AutoBotz/ReGain/{revision}/{name}"
    assert fetch(url)==subprocess.check_output(["git","show",revision+":"+name])
    public.setdefault("public_candidate_files",[]).append(name)
emit("public.json",public)
if issues or unresolved or repo["visibility"] != "public":
    raise SystemExit("Release inventory failed. Inspect inventory.json and public.json in runs/g5.")
print("files",len(files),"objects",checked,"findings",len(issues),"unresolved links",unresolved,"checked links",len(links),"wheels",len(wheels),"public",repo["visibility"])
