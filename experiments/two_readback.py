"""Replay the original per-joint approvals against every retained observation, solver row and final state."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import struct

import mujoco
import numpy as np

from experiments import authority_v2, two_matched
from experiments.matched_native import dump
from experiments.transfer import smooth_fraction
from protocol.native_loop import _decision
from protocol.roles import LimbRoles
from sim.g0_probe import integration_state


def bits(x):
    return struct.pack(">d",x)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def audit(directory, host=None):
    cfg,matrix=two_matched.config()
    results=json.loads((directory/"results.json").read_bytes())["trials"]
    require(len(results)==80,"expected all 80 original trials")
    host_hashes={}
    if host:
        host_audit=json.loads((host/"reintegration.json").read_bytes())
        require(host_audit["status"]=="PASS","host baseline has no successful replay")
        host_hashes=host_audit["trials"]
    count=steps=matched=0
    summaries={}
    with gzip.open(directory/"cycles.jsonl.gz","rt") as raw, gzip.open(directory/"substeps.csv.gz","rt") as physics:
        entries=map(json.loads,raw)
        rows=csv.DictReader(physics)
        for result in results:
            direction,offset,rep,arm=(result[k] for k in ("direction","offset_m_s","repeat","arm"))
            key=f"{direction}/{offset}/{rep}/{arm}"
            index=matrix["root_x_velocity_offsets_m_s"].index(offset)
            state=np.load(directory/"states"/f"{direction}-{index}-{rep}.npy",allow_pickle=False)
            require(two_matched.digest(state)==result["initial_state_sha256"],key+" initial state")
            plant=authority_v2.plant()
            mujoco.mj_setState(plant.model,plant.data,state,mujoco.mjtState.mjSTATE_INTEGRATION)
            mujoco.mj_forward(plant.model,plant.data)
            step=0
            commands=hashlib.sha256()
            def check_row(command):
                row=next(rows)
                require(row["session_id"]==result["session_id"] and int(row["step"])==step,key+" solver identity")
                measured=authority_v2.sample(plant,step,command)
                for field,val in measured.items():
                    if isinstance(val, (bool, np.bool_)):
                        equal = row[field] == str(bool(val))
                    else:
                        equal = bits(float(row[field])) == bits(val)
                    require(equal, f"{key} step {step} {field}")
            check_row((0.0,0.0))
            for seq in range(1,result["attempted"]+1):
                e=next(entries)
                obs=e["observation"]
                require(e["session_id"]==result["session_id"] and e["seq"]==seq and e["first_step"]==step+1,key+" identity")
                fresh=plant.observation(e["session_id"],seq,int(obs["host_sent_monotonic_ns"]))
                require(fresh==obs,f"{key} cycle {seq} observation")
                if e["applied"] is None:
                    require(e["last_step"]==step and seq==result["attempted"],key+" stepped after stop")
                    continue
                payload=json.dumps(e["decision"],allow_nan=False,separators=(",",":")).encode()
                decision=_decision(payload,roles=LimbRoles.TWO)
                require((decision.session_id,decision.seq,decision.host_token)==
                        (e["session_id"],seq,obs["host_sent_monotonic_ns"]),key+" wire identity")
                for joint,val in zip(decision.joints,e["applied"],strict=True):
                    require(joint.status=="APPROVED" and bits(joint.command)==bits(val),key+" unapproved joint")
                    commands.update(bits(val))
                require(0<e["last_step"]-step<=matrix["physics_steps_per_control"],key+" interval length")
                while step<e["last_step"]:
                    step+=1
                    frac=authority_v2.movement(smooth_fraction(step,cfg["transfer_steps"]),direction)
                    plant.transfer_step(frac,cfg["flexion_rad"],tuple(e["applied"]))
                    check_row(e["applied"])
                count+=1
            require(step==result["steps"] and two_matched.digest(integration_state(plant))==result["final_state_sha256"],
                    key+" final state")
            steps+=step
            summaries[key]={"commands_sha256":commands.hexdigest(),"initial_state":result["initial_state_sha256"],
                            "final_state":result["final_state_sha256"],"approved":result["approved"],"steps":step}
            if host:
                require(summaries[key]==host_hashes[key],key+" differs from host reference")
                matched+=1
        require(next(entries,None) is None and next(rows,None) is None,"unexpected trailing evidence")
    report={"status":"PASS","mode":"OFFLINE REINTEGRATION","cycles":count,"substeps":steps,"final_states":len(results),
            "host_reference_matches":matched,"trials":summaries}
    dump(directory/"reintegration.json",report)
    print(f"{count} approved frames, {steps} physics substeps and {len(results)} final states verified",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory",type=Path)
    p.add_argument("--compare-host",type=Path)
    a=p.parse_args()
    audit(a.directory,a.compare_host)
