"""Read the owner-registered status node during a fresh two-ankle X2 transfer."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time

from experiments import authority_v2, two_matched
from experiments.matched_native import dump
from experiments.role_equivalence import host_manifest
from protocol.qnx_ssh_session import guest_command
from protocol.two_guest import RUNTIME, open_pair, verify_freeze


SESSION = "two-diag-v2"


def run(out, condition, label):
    if label and not re.fullmatch("[a-z0-9]{1,16}",label):
        raise ValueError("invalid trace label")
    cfg,matrix=two_matched.config()
    weight=float(authority_v2.plant().weight_n)
    identity=dict(session_id=SESSION,direction="right-to-left",offset_m_s=0.0,repeat=1,arm="X2")
    state,_,setup=authority_v2.condition(cfg,identity["direction"],0.0)
    out.mkdir(parents=True,exist_ok=False)
    prefix=guest_command(RUNTIME,[])[:-3]
    def execute(module,*args,**kw):
        return subprocess.run([*prefix,"-B","-m",module,*args],timeout=18,check=True,**kw)
    def trace(action,**kw):
        return execute("experiments.trace_native",label,"--guest",action,**kw)
    if label: trace("armed")
    pins=verify_freeze()
    dump(out/"manifest.json",{"mode":"NATIVE-QNX diagnostic run","host_conditions":host_manifest(condition),
                              "trace_label":label,"executables":pins["guest_elf_sha256"]})
    peer=open_pair(SESSION,"X2","right-to-left",weight,out,degraded=True,faults=True,diagnostic=True,trace=bool(label))
    reads=[]
    def inject(current,seq,obs):
        if label and seq==38: trace("start")
        if seq==41: current.fault_policy("kill-left")
    def observe(e,row,plant):
        if e["seq"] not in (35,41,65):
            return
        p=execute("protocol.diag_guest","read",capture_output=True,text=True)
        fields=dict(item.split("=",1) for item in p.stdout.strip().split())
        j=e["decision"]["joints"]
        ok=(fields["session"]==SESSION and fields["generation"]=="1" and int(fields["seq"])==e["seq"] and
            fields["right_state"]=="ACTIVE" and fields["right_reason"]=="0" and j["right_ankle"]["status"]=="APPROVED" and
            ((e["seq"]<41 and fields["left_state"]=="ACTIVE" and fields["left_reason"]=="0") or
             (e["seq"]>=41 and fields["left_state"]=="DEGRADED" and fields["left_reason"] in ("8","11") and
              j["left_ankle"]["status"]=="DEGRADED_APPROVED")))
        reads.append({"cycle":e["seq"],"device_output":p.stdout.strip(),"matches_pair":ok})
        dump(out/"device-reads.json",reads)
    with gzip.open(out/"cycles.jsonl.gz","wt") as log:
        _,metrics=two_matched.trial(state,setup,cfg,matrix,identity,peer,
            lambda e:log.write(json.dumps(e,separators=(",",":"))+"\n"),inject=inject,on_cycle=observe)
    result={"measurements":metrics,"device_reads":reads,"status":"PASS" if len(reads)==3 and all(r["matches_pair"] for r in reads) else "FAIL"}
    if label:
        for _ in range(15):
            try:
                value=trace("status",capture_output=True).stdout.strip()
                break
            except subprocess.CalledProcessError:
                time.sleep(0.4)
        else: raise RuntimeError("trace logger exit unavailable")
        if value!=b"0": raise RuntimeError("trace logger failed")
        path=out/"capture.kev"
        with path.open("xb") as stream: trace("fetch",stdout=stream)
        result["capture"]={"bytes":path.stat().st_size,"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"logger_exit":0}
    dump(out/"results.json",result)
    print(result["status"],len(reads),"status reads",metrics["termination"])
    return 0 if result["status"]=="PASS" else 1


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    p.add_argument("--owner-condition",required=True)
    p.add_argument("--trace-label")
    a=p.parse_args()
    raise SystemExit(run(a.output,a.owner_condition,a.trace_label))
