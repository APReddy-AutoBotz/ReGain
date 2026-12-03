"""Independently advance recorded T28/T29 approvals and tabulate each physical outcome."""
import argparse
import gzip
import json
from pathlib import Path

import mujoco
import numpy as np

from experiments import authority, authority_v2, two_matched
from experiments.matched_native import dump
from experiments.transfer import smooth_fraction
from protocol.native_loop import _decision
from protocol.roles import LimbRoles
from sim.g0_probe import integration_state


def readback(out, normal):
    cfg,matrix=two_matched.config()
    trials=json.loads((out/"results.json").read_bytes())
    state=np.load(normal/"states/right-to-left-2-1.npy",allow_pickle=False)
    summary=[]
    for run in trials["runs"]:
        t=run["metrics"]
        plant=authority_v2.plant()
        mujoco.mj_setState(plant.model,plant.data,state,mujoco.mjtState.mjSTATE_INTEGRATION)
        mujoco.mj_forward(plant.model,plant.data)
        rows=[authority_v2.sample(plant,0,(0.0,0.0))]
        approved=[]
        injected=[]
        failure=None
        with gzip.open(out/(t["session_id"]+".jsonl.gz"),"rt") as data:
            for f in map(json.loads,data):
                seq=f["seq"]
                obs=f["observation"]
                fresh=plant.observation(t["session_id"],seq,int(obs["host_sent_monotonic_ns"]))
                if run["scenario"]=="invalid-degraded" and seq==71:
                    injected.append({"seq":seq,"original_pitch":fresh["torso_pitch_rad"],"injected_pitch":obs["torso_pitch_rad"]})
                    fresh["torso_pitch_rad"]=0.75
                if fresh!=obs or f["first_step"]!=len(rows):
                    raise ValueError(f"{t['session_id']} cycle {seq} differs from the retained plant")
                if f["applied"] is None:
                    if f["last_step"]!=len(rows)-1:
                        raise ValueError("physics advanced on STOP")
                    failure=f["stop"]
                    continue
                wire=_decision(json.dumps(f["decision"]).encode(),allow_degraded=True,roles=LimbRoles.TWO)
                pair=tuple(j.command for j in wire.joints)
                if (list(pair)!=f["applied"] or (wire.session_id,wire.seq,wire.host_token)!=
                        (t["session_id"],seq,obs["host_sent_monotonic_ns"]) or
                        any(j.status not in ("APPROVED","DEGRADED_APPROVED") for j in wire.joints)):
                    raise ValueError("applied pair lacked authority")
                approved.append(pair)
                for step in range(len(rows),f["last_step"]+1):
                    plant.transfer_step(smooth_fraction(step,cfg["transfer_steps"]),cfg["flexion_rad"],pair)
                    rows.append(authority_v2.sample(plant,step,pair))
                    failure=authority.abort_reason(rows[-1],cfg)
        if two_matched.digest(integration_state(plant))!=t["final_state_sha256"]:
            raise ValueError("fault trial final state diverged")
        metrics=two_matched.measure(rows,failure,plant.weight_n,cfg,matrix,"right-to-left",approved)
        if any(t[key]!=v for key,v in metrics.items()):
            raise ValueError("physical outcome differs from the original trial")
        summary.append({"session":t["session_id"],"checked_pairs":len(approved),"verified_substeps":len(rows)-1,
                        "injected":injected,"final_state_sha256":t["final_state_sha256"]})
    dump(out/"reintegration.json",{"status":"PASS","trials":summary})
    def row(label,t):
        def n(k):
            v=t[k]
            return f"{v:.5f}" if v is not None else "unobserved"
        return "| "+" | ".join([label,str(t["steps"]),str(t["completed"]),n("left_peak_resultant_n"),n("right_peak_resultant_n"),
              n("peak_abs_support_x_n"),n("rms_support_x_n"),n("peak_abs_support_z_n"),n("peak_abs_support_y_nm"),
              n("peak_abs_pitch_rad"),t["termination"]])+" |"
    lines=["# Native fault outcomes against the unfaulted X2 transfer","",
           "The peaks use the original scoring window. An early STOP can leave only part of the window observed. "
           "Every peak below describes the measured portion only. Support and absolute pitch span all recorded steps.","",
           "| Case / repeat | Steps | Completed | Left peak N | Right peak N | Peak horizontal support N | RMS horizontal support N | Peak vertical support N | Peak support moment N m | Peak pitch rad | Termination |",
           "|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---|",row("Unfaulted X2",trials["unfaulted"])]
    for r in trials["runs"]:
        lines.append(row(r["scenario"]+" / "+str(r["metrics"]["repeat"]),r["metrics"]))
    lines.extend(["","[Native per-cycle outcomes](results.json) / [Independent final-state replay](reintegration.json)"])
    (out/"physical-outcomes.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    print("Reintegrated",len(summary),"fault transfers,",sum(r["verified_substeps"] for r in summary),"solver steps")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("faults",type=Path)
    p.add_argument("normal",type=Path)
    a=p.parse_args()
    readback(a.faults,a.normal)
