"""Reintegrate recorded native decisions offline and compare every observed Walker state."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

import mujoco

from experiments import authority
from experiments.transfer import TransferWalker, smooth_fraction
from sim.g0_probe import integration_state


def state(plant):
    values = integration_state(plant)
    return values, hashlib.sha256(values.astype("<f8").tobytes()).hexdigest()


def check(holds, detail):
    if not holds:
        raise ValueError(detail)


def replay(folder):
    result = json.loads((folder / "results.json").read_bytes())
    cfg = json.loads(authority.CONFIG.read_bytes())
    counts = {"observations": 0, "native_approvals": 0, "substeps": 0, "final_states": 0,
              "conditioning_snapshots": 0, "stopped_requests": 0}
    snapshots = {}
    sessions = []
    for setup in result["conditioning"]:
        sessions.append(setup)
        sessions.extend(t for t in result["trials"] if t["conditioning_id"] == setup["session_id"])
    with gzip.open(folder / "requests.jsonl.gz", "rt", encoding="utf-8") as raw:
        requests = map(json.loads, raw)
        for session in sessions:
            sid = session["session_id"]
            conditioning = session["stage"] == "conditioning"
            walker = TransferWalker(free_pitch=True)
            if not conditioning:
                mujoco.mj_setState(walker.model, walker.data, snapshots[session["conditioning_id"]],
                                   mujoco.mjtState.mjSTATE_INTEGRATION)
                mujoco.mj_forward(walker.model, walker.data)
            check(state(walker)[1] == session["initial_state_sha256"], sid + " initial state")
            step = 0
            for seq in range(1, session["attempted"] + 1):
                record = next(requests)
                obs = record["observation"]
                check(record["session_id"] == sid and record["seq"] == seq, sid + " request sequence")
                rebuilt = walker.observation(sid, seq, int(obs["host_sent_monotonic_ns"]))
                check(rebuilt == obs, f"{sid}/{seq} observed state differs")
                counts["observations"] += 1
                check(record["first_step"] == step + 1, f"{sid}/{seq} first step")
                if record["status"] == "STOP":
                    check(record["last_step"] == step and seq == session["attempted"], sid + " STOP")
                    counts["stopped_requests"] += 1
                    continue
                decision = record["native_reply"]
                check(decision["status"] == "APPROVED" and decision["seq"] == seq and
                      decision["session_id"] == sid and decision["host_sent_monotonic_ns"] == obs["host_sent_monotonic_ns"],
                      f"{sid}/{seq} native decision identity")
                control = decision["ankle_ctrl"]
                check(control == record["approved_command"], f"{sid}/{seq} command")
                counts["native_approvals"] += 1
                for step in range(record["first_step"], record["last_step"] + 1):
                    if conditioning:
                        flexion = cfg["flexion_rad"] * smooth_fraction(step, cfg["setup_ramp_steps"])
                        walker.transfer_step(0.0, flexion, control)
                    else:
                        fraction = smooth_fraction(step, cfg["transfer_steps"])
                        walker.transfer_step(fraction, cfg["flexion_rad"], control)
                    counts["substeps"] += 1
            check(step == session["physics_steps"], sid + " step count")
            check(state(walker)[1] == session["final_state_sha256"], sid + " final state")
            counts["final_states"] += 1
            if conditioning:
                if session["completed"]:
                    walker.data.joint("rootx").qvel[0] += session["offset_m_s"]
                    mujoco.mj_forward(walker.model, walker.data)
                snapshots[sid], digest = state(walker)
                check(digest == session["snapshot_sha256"], sid + " conditioned state")
                counts["conditioning_snapshots"] += 1
        check(next(requests, None) is None, "unaccounted request")
    return {"mode":"OFFLINE readback of recorded live QNX decisions", "status":"PASS", "checked":counts}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    report = replay(args.folder)
    with (args.folder / "physics-readback.json").open("x", encoding="utf-8") as output:
        json.dump(report, output, indent=2)
        output.write("\n")
    print(json.dumps(report))
