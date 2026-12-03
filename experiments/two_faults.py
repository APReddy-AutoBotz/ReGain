"""Native ownership and per-leg isolation runs under the preregistered matched protocol."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess

from experiments import authority_v2, two_matched
from experiments.matched_native import dump
from experiments.role_equivalence import host_manifest
from protocol.two_guest import open_pair, verify_freeze


ISOLATION = ["kill-left","kill-right","kill-both","hang-left","hang-right","hang-both"]
SCENARIOS = ["wrong-joint","duplicate","missing",*ISOLATION,"invalid-degraded","restart-degraded","default-off",
             "loss-ingress","loss-supervisor","loss-channel"]
JOINTS = ("left_ankle","right_ankle")


def expected_legs(scenario):
    if scenario.endswith("-both"):
        return set(JOINTS)
    if scenario.endswith("right"):
        return {"right_ankle"}
    return {"left_ankle"}


def assess(scenario, frames, metrics):
    stop = scenario not in [*ISOLATION, "restart-degraded"]
    first_stop = 71 if scenario=="invalid-degraded" else 41
    errors=[]
    def check(test,text):
        if not test and text not in errors:
            errors.append(text)
    check(all(f["applied"] is not None and f["last_step"]-f["first_step"]==3 for f in frames[:40]),"clean prefix")
    for f in frames:
        seq=f["seq"]
        if stop and seq==first_stop:
            check(f["applied"] is None and f["last_step"]==f["first_step"]-1,"terminal physics was advanced")
            if scenario not in ("loss-channel","loss-supervisor","loss-ingress"):
                d=f["decision"]
                why={"wrong-joint":"UNAUTHORIZED","duplicate":"OVERLAP","missing":"TIMEOUT",
                     "default-off":"DISCONNECTED","invalid-degraded":"INVALID_OBS"}[scenario]
                check(bool(d) and all(j["status"]=="STOP" and j["reason"]==why for j in d["joints"].values()),
                      "missing or incorrect whole-session terminal decision")
            continue
        check(f["applied"] is not None and f["decision"] is not None,"missing approved pair")
        if f["applied"] is None or f["decision"] is None:
            continue
        if seq<41:
            check(all(j["status"]=="APPROVED" for j in f["decision"]["joints"].values()),"pre-fault state")
        elif scenario in ISOLATION or scenario in ("invalid-degraded","restart-degraded"):
            for i,joint in enumerate(JOINTS):
                d=f["decision"]["joints"][joint]
                if joint in expected_legs(scenario):
                    check(d["status"]=="DEGRADED_APPROVED","faulted leg failed to latch")
                    old=frames[seq-2]["applied"][i]
                    expected=max(0,abs(old)-0.02)*(1 if old>=0 else -1)
                    check(abs(d["command"]-expected)<=1e-12,"fallback slew or hold")
                    if seq>=65:
                        check(d["command"]==0,"faulted leg missed 25-cycle zero limit")
                else:
                    check(d["status"]=="APPROVED","healthy policy lost authority")
    if stop:
        check(frames[-1]["seq"]==first_stop and metrics["steps"]==(first_stop-1)*4,"unexpected STOP cycle")
    else:
        check(metrics["approved"]>=65,"insufficient post-fault observations")
        check(len(frames)==metrics["approved"],"unrequested terminal gate failure")
    return errors


def run(out, normal, condition):
    pins=verify_freeze()
    cfg,matrix=two_matched.config()
    out.mkdir(parents=True,exist_ok=False)
    dump(out/"manifest.json",{"mode":"NATIVE-QNX","host_conditions":host_manifest(condition),
         "git_head":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
         "program":pins["guest_elf_sha256"]["regain-two-loop"],"fault_before_cycle":41,
         "secondary_fault_before_cycle":71,"policy_budget_ms":50,"watchdog_ms":250})
    reference=next(t for t in json.loads((normal/"results.json").read_bytes())["trials"] if
                   t["direction"]=="right-to-left" and t["offset_m_s"]==0 and t["repeat"]==1 and t["arm"]=="X2")
    state,_,setup=authority_v2.condition(cfg,"right-to-left",0.0)
    if reference["initial_state_sha256"]!=two_matched.digest(state):
        raise ValueError("fault study initial state differs from normal")
    runs=[]
    for scenario in SCENARIOS:
        for rep in (1,2):
            session=f"two-f-{scenario}-{rep}"
            identity=dict(session_id=session,direction="right-to-left",offset_m_s=0.0,repeat=rep,arm="X2")
            frames=[]
            actions=[]
            def inject(peer,seq,obs):
                action=None
                if seq==41:
                    action="kill-left" if scenario in ("invalid-degraded","restart-degraded","default-off") else scenario
                elif seq==71 and scenario=="invalid-degraded":
                    obs["torso_pitch_rad"]=0.75
                    actions.append({"seq":seq,"action":"injected pitch","value":0.75})
                elif seq==71 and scenario=="restart-degraded":
                    action="restart-left"
                if action=="loss-channel":
                    peer._proc.kill()
                    actions.append({"seq":seq,"action":"closed disposable transport process"})
                elif action:
                    actions.append({"seq":seq,"action":action})
                    peer.fault_policy(action)
                    actions[-1]["acknowledged"]=True
            try:
                peer=open_pair(session,"X2","right-to-left",reference["weight_n"],out,
                               degraded=scenario in [*ISOLATION,"invalid-degraded","restart-degraded"],faults=True)
                rows,m=two_matched.trial(state,setup,cfg,matrix,identity,peer,frames.append,inject=inject)
            except Exception as exc:
                dump(out/"interruption.json",{"scenario":scenario,"repeat":rep,"error":str(exc),
                                               "frames_retained":len(frames),"actions":actions})
                with gzip.open(out/(session+"-interrupted.jsonl.gz"),"wt") as stream:
                    for f in frames: stream.write(json.dumps(f,separators=(",",":"))+"\n")
                raise
            with gzip.open(out/(session+".jsonl.gz"),"wt") as stream:
                for f in frames: stream.write(json.dumps(f,separators=(",",":"))+"\n")
            errors=assess(scenario,frames,m)
            summary={"scenario":scenario,"metrics":m,"actions":actions,"errors":errors,"pass":not errors}
            runs.append(summary)
            dump(out/(session+".json"),summary)
            print(session,"PASS" if not errors else errors,m["termination"],flush=True)
    for s in SCENARIOS:
        a,b=[r for r in runs if r["scenario"]==s]
        for k in ("final_state_sha256","steps","approved","termination","completed"):
            if a["metrics"][k]!=b["metrics"][k]:
                for r in (a,b):
                    r["pass"]=False; r["errors"].append("repeats differ: "+k)
    dump(out/"results.json",{"unfaulted":reference,"runs":runs,"pass":all(r["pass"] for r in runs)})
    return 0 if all(r["pass"] for r in runs) else 1


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path);p.add_argument("native_matrix",type=Path)
    p.add_argument("--owner-condition",required=True)
    a=p.parse_args()
    raise SystemExit(run(a.output,a.native_matrix,a.owner_condition))
