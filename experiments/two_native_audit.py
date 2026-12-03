"""Check the native launcher's kernel-bound identities and effective scheduling logs for each matched run."""
import argparse
import json
from pathlib import Path
import re

from experiments.matched_native import dump


def audit(directory):
    runs=json.loads((directory/"results.json").read_bytes())["trials"]
    receipts=[]
    for t in runs:
        raw=(directory/"native-stderr"/(t["session_id"]+".log")).read_text()
        scheduling={}
        # The role logger writes one complete record with write(2). Its record
        # can interrupt an ingress or supervisor stdio line in the shared pipe.
        role_line = re.compile(r"role=[a-z-]+ fifo=\d+ scheduler=\d+ requested=\d+ assigned=\d+ "
                               r"effective=\d+ set_error=\d+ get_error=\d+\n")
        for line in role_line.findall(raw):
            fields=dict(x.split("=",1) for x in line.split())
            if fields["role"] in scheduling:
                raise ValueError("duplicate role report: "+t["session_id"])
            scheduling[fields["role"]]={k:int(v) for k,v in fields.items() if k!="role"}
        events=role_line.sub("",raw)
        peers={int(role):int(pid) for role,pid in re.findall(r"bound role=(\d+) pid=(\d+) scoid=\d+",events)}
        if peers.keys()!={0,1,2} or len(set(peers.values()))!=3:
            raise ValueError("ingress and policy PIDs must be distinct")
        if scheduling.keys()!={"supervisor","ingress","dispatch","left-policy","right-policy"}:
            raise ValueError("missing scheduling receipt for "+t["session_id"])
        for p in scheduling.values():
            if p["get_error"] or p["set_error"] or p["fifo"]!=p["scheduler"] or not p["effective"]==p["assigned"]==p["requested"]:
                raise ValueError("unverified effective scheduling")
        levels={k:v["effective"] for k,v in scheduling.items()}
        if not levels["supervisor"]>levels["ingress"]==levels["dispatch"]>levels["left-policy"]==levels["right-policy"]:
            raise ValueError("unexpected role priority order")
        service=re.findall(r"service_decision seq=1 channel=fixed assigned=(\d+) effective=(\d+)",events)
        if service!=[(str(levels["supervisor"]),str(levels["supervisor"]))]:
            raise ValueError("supervisor execution priority differed from launcher")
        receipts.append({"session":t["session_id"],"ingress_pid":peers[0],"left_policy_pid":peers[1],
                         "right_policy_pid":peers[2],"effective_fifo":levels})
    dump(directory/"process-audit.json",{"status":"PASS","verified_sessions":len(receipts),"sessions":receipts})
    print(len(receipts),"sessions with distinct bound policy PIDs and verified effective FIFO priorities")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory",type=Path)
    audit(p.parse_args().directory)
