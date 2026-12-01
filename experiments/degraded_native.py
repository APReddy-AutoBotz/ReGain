"""T18 restricted-transfer faults on an actual QNX policy child."""
import argparse
import json
import math
from pathlib import Path
import time
from uuid import uuid4

from experiments import authority
from experiments.g3_transport import native_command
from experiments.matched_native import RecordingSession, dump, physics_row
from experiments.transfer import smooth_fraction
from protocol.host_gate import GateStopped
from studio.live import MATCHED, SCENARIO, _restore

METRICS = ("right_peak_resultant_n", "peak_abs_support_x_n", "peak_abs_pitch_rad")
CASES = ("kill-1", "kill-2", "hang-1", "hang-2", "invalid", "restart", "disabled")


def trial(case, *, start_trace=None):
    plant, initial = _restore(0)
    sid = "t18-" + uuid4().hex
    enabled = case != "disabled"
    action = "hang" if case.startswith("hang") else "kill"
    config = {**SCENARIO, "right_normal_capacity_fraction_weight": 0.8}
    cmd = native_command(sid, "C", float(plant.weight_n), 0.8, p1=True,
                         policy_budget_ms=50 if enabled else None, fault_panel=True, trace=start_trace is not None)
    physics = [physics_row(plant, 0)]
    records, signals = [], []
    reason = None
    with RecordingSession(cmd, sid, "C", startup_timeout_s=20, allow_degraded=enabled) as peer:
        for seq in range(1, 261):
            if seq == 36 and start_trace is not None:
                start_trace()
            obs = plant.observation(sid, seq, time.monotonic_ns())
            if case == "invalid" and seq == 71:
                obs["torso_pitch_rad"] = 0.75
            before = len(physics) - 1
            applied = None

            def advance(command):
                nonlocal applied, reason
                applied = command
                for _ in range(4):
                    step = len(physics)
                    plant.transfer_step(smooth_fraction(step, config["transfer_steps"]), config["flexion_rad"], command)
                    row = physics_row(plant, step)
                    physics.append(row)
                    reason = authority.abort_reason(row, config)
                    if reason:
                        break

            peer.last_body = None
            try:
                if seq == 41 or (seq == 71 and case == "restart"):
                    inject = action if seq == 41 else "restart"
                    peer.fault_policy(inject)
                    signals.append({"before_seq": seq, "action": inject, "receipt": peer.packet()})
                    peer.last_body = None
                reply = peer.cycle(obs, advance)
                status = reply.status
            except (GateStopped, OSError) as err:
                reason, status = str(err), "STOP"
            records.append({"seq": seq, "status": status, "command": applied, "steps": len(physics)-1-before,
                            "observation": obs, "native_reply": peer.packet()})
            if reason:
                break
    metrics = authority.metrics(physics, reason, float(plant.weight_n), config)
    expected_reason = "POLICY_BUDGET" if action == "hang" else "DISCONNECTED"
    active = records[:40]
    degraded = [r for r in records if r["status"] == "DEGRADED_APPROVED"]
    clean = (all(r["steps"] == 0 for r in records if r["status"] == "STOP") and
             all(r["steps"] in range(1,5) for r in records if r["status"] != "STOP"))
    ok = (clean and len(active) == 40 and all(r["status"] == "APPROVED" for r in active)
          and len(signals) == (2 if case == "restart" else 1))
    if enabled:
        cutoff = 70 if case == "invalid" else len(records)
        ok &= (len(degraded) >= 25 and all(r["status"] == "DEGRADED_APPROVED" and
               r["native_reply"]["reason"] == expected_reason for r in records[40:cutoff])
               and all(r["command"] == 0 for r in degraded[24:]))
        if case == "invalid":
            last = records[-1]
            ok &= (last["seq"] == 71 and last["status"] == "STOP" and reason == "INVALID_OBS"
                   and last["native_reply"]["ankle_ctrl"] is None)
    else:
        ok &= len(records) == 41 and records[-1]["status"] == "STOP" and not degraded
    return {"case": case, "status": "PASS" if ok else "FAIL", "session": sid, "initial": initial,
            "channel_exit": peer.returncode, "policy_budget_ms": 50 if enabled else None, "signals": signals,
            "actual_steps": len(physics)-1, "metrics": metrics, "cycles": records}


def run(folder, cases):
    folder.mkdir(parents=True, exist_ok=False)
    results = {}
    for case in cases:
        try:
            result = trial(case)
        except (OSError, RuntimeError, ValueError) as error:
            result = {"case": case, "status": "FAIL", "error": str(error)}
        results[case] = result
        dump(folder / (case + ".json"), result)
        print(case, result["status"], flush=True)
    pairs = {}
    for action in ("kill", "hang"):
        if action+"-1" not in results or action+"-2" not in results:
            continue
        a, b = results[action+"-1"], results[action+"-2"]
        same = a["status"] == b["status"] == "PASS"
        if same:
            same = (len(a["cycles"]) == len(b["cycles"]) and a["metrics"]["completed"] == b["metrics"]["completed"]
                    and all(math.isclose(x["command"], y["command"], rel_tol=0, abs_tol=1e-8)
                            for x, y in zip(a["cycles"], b["cycles"]))
                    and all(math.isclose(a["metrics"][k], b["metrics"][k], rel_tol=0, abs_tol=1e-8) for k in METRICS))
        pairs[action] = same
    passive, = (t for t in json.loads((MATCHED / "results.json").read_bytes())["trials"]
                if t["arm"] == "passive" and t["offset_m_s"] == 0 and t["profile"] == "restricted" and t["repeat"] == 1)
    ok = all(r["status"] == "PASS" for r in results.values()) and all(pairs.values())
    summary = {"status": "PASS" if ok else "FAIL", "cases": {k:r["status"] for k,r in results.items()},
               "repeats_match": pairs, "metrics": {k:r.get("metrics") for k,r in results.items()},
               "g3_passive": {k:passive[k] for k in ("completed", *METRICS)}}
    dump(folder / "summary.json", summary)
    return ok


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output", type=Path)
    ap.add_argument("--case", choices=CASES)
    args = ap.parse_args()
    raise SystemExit(not run(args.output, (args.case,) if args.case else CASES))
