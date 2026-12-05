"""Offline G3 Arm A reference, with exact archive checks and comparison to live host K0."""
import argparse
import base64
import csv
import gzip
import itertools
import json
from pathlib import Path

import mujoco
import numpy as np

from experiments import authority
from experiments.above_knee_calibration import G3
from experiments.above_knee_feasibility import DRIVERS, digest, sample, save_json
from experiments.above_knee_readback import FIELDS, columns, measure, write_csv
from experiments.transfer import TransferWalker, smooth_fraction
from sim.g0_probe import integration_state


def replay(matrix, output):
    cfg = json.loads(authority.CONFIG.read_bytes())
    manifest = json.loads((matrix / "manifest.json").read_bytes())
    sessions = {s["session_id"]: s for s in map(json.loads, (matrix/"sessions.jsonl").read_text().splitlines())}
    trials = {t["session_id"]: t for t in json.loads((G3/"results.json").read_bytes())["trials"]
              if t["arm"] == "A" and t["repeat"] == 1}
    with gzip.open(G3/"states.jsonl.gz", "rt") as f:
        states = {s["conditioning_id"]: s for s in map(json.loads, f)}
    rebuilt = {}
    with gzip.open(G3/"requests.jsonl.gz", "rt") as f:
        for sid, records in itertools.groupby(map(json.loads, f), lambda r: r["session_id"]):
            if sid not in trials:
                continue
            t = trials[sid]
            p = TransferWalker(free_pitch=True)
            state = np.frombuffer(base64.b64decode(states[t["conditioning_id"]]["data_base64"]), dtype="<f8").copy()
            mujoco.mj_setState(p.model, p.data, state, mujoco.mjtState.mjSTATE_INTEGRATION)
            mujoco.mj_forward(p.model, p.data)
            assert digest(integration_state(p)) == t["initial_state_sha256"]
            drivers = {j: p.data.joint(j) for j in DRIVERS}
            rows = [sample(p, 0, 0.0, drivers)]
            for seq, r in enumerate(records, 1):
                o = r["observation"]
                assert p.observation(sid, seq, int(o["host_sent_monotonic_ns"])) == o
                assert r["seq"] == seq and r["approved_command"] == r["native_reply"]["ankle_ctrl"]
                for step in range(r["first_step"], r["last_step"] + 1):
                    p.transfer_step(smooth_fraction(step, cfg["transfer_steps"]), cfg["flexion_rad"], r["approved_command"])
                    rows.append(sample(p, step, r["approved_command"], drivers))
            assert seq == 260 and len(rows) == 1041 and digest(integration_state(p)) == t["final_state_sha256"]
            rebuilt[t["profile"], t["offset_m_s"]] = (t, columns(rows))
    assert len(rebuilt) == 10
    results, checks = [], []
    for fault in (41, 83):
        with gzip.open(matrix/f"steps-1-right-to-left-{fault}.csv.gz", "rt", newline="") as f:
            for sid, group in itertools.groupby(csv.DictReader(f), lambda r: r["session_id"]):
                s = sessions[sid]
                if s["arm"] == "K0":
                    live = columns(group)
                    live_session = s
                if s["arm"] != "K1":
                    continue
                t, x = rebuilt[s["profile"], s["offset_m_s"]]
                ref = columns(group)
                ident = dict(live_session, arm="K0-G3-replay", completed=t["completed"], steps=t["physics_steps"])
                results.append(dict(**{k: ident[k] for k in FIELDS}, archive_session=t["session_id"],
                                    termination=t["termination"], **measure(ident, x, ref, manifest)))
                u, g = live["left_ctrl"][1::4], x["left_ctrl"][1::4]
                mismatches = np.flatnonzero(u.view(np.uint64) != g.view(np.uint64))
                checks.append(dict(fault_cycle=fault, profile=s["profile"], offset_m_s=s["offset_m_s"],
                                   live_session=live_session["session_id"], archive_session=t["session_id"],
                                   initial_hash_equal=live_session["initial_state"] == t["initial_state_sha256"],
                                   live_final_hash_equal=live_session["final_state"] == t["final_state_sha256"],
                                   replay_final_hash_equal=True, exact_commands=int(len(u) - len(mismatches)),
                                   first_unequal_cycle=int(mismatches[0])+1 if len(mismatches) else None,
                                   max_abs_command_delta=float(np.max(abs(u-g))),
                                   **{f"max_abs_{col}_delta": float(np.max(abs(live[col]-x[col])))
                                      for col in ("left_resultant_n", "right_resultant_n", "knee_rad")}))
    assert len(results) == 20 and all(c["initial_hash_equal"] for c in checks)
    output.mkdir(parents=True, exist_ok=False)
    write_csv(output/"per-run.csv", results)
    save_json(output/"reference-checks.json", checks)
    print("10/10 archived trajectories exact, 20 fault-window comparisons")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("matrix", type=Path)
    ap.add_argument("new_output", type=Path)
    args = ap.parse_args()
    replay(args.matrix, args.new_output)
