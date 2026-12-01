"""Paired multi-cycle native C and C-ablation smoke through the G1 transition window."""

import argparse
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
import uuid

import mujoco

from experiments import authority
from experiments.native_authority import one_interval
from experiments.transfer import TransferWalker
from protocol.host_gate import GateStopped
from protocol.native_loop import NativeSession
from protocol.qnx_ssh_session import guest_command
from sim.g0_probe import integration_state
from sim.walker import MODEL_XML


ROOT = Path(__file__).resolve().parents[1]
INPUTS = ("experiments/native_feedback.py", "experiments/native_authority.py", "experiments/transfer.py",
          "experiments/authority.py", "experiments/authority-v1.json", "experiments/free-pitch-v1.json",
          "sim/walker.py", "sim/g0_probe.py", "protocol/observation.py", "protocol/host_gate.py",
          "protocol/native_loop.py", "protocol/qnx_ssh_session.py", "controller/core/policy.cpp",
          "controller/qnx/native_loop.cpp", "controller/supervision/guard.cpp", "build/qnx/regain-loop")
ARMS = ("C", "C-ablation")
HOST_TIMEOUT_NS = 5_000_000_000
ARM_TIMEOUT_S = 90


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def arm_run(arm, runtime, initial, cfg, cycles, log):
    plant = TransferWalker(free_pitch=True)
    mujoco.mj_setState(plant.model, plant.data, initial, mujoco.mjtState.mjSTATE_INTEGRATION)
    mujoco.mj_forward(plant.model, plant.data)
    weight = float(plant.weight_n)
    session = "feedback-" + uuid.uuid4().hex
    command = ["regain-loop", session, arm, format(weight, ".17g"), "0.8"]
    state_hash = hashlib.sha256(integration_state(plant).astype("<f8").tobytes()).hexdigest()
    summary = {"arm": arm, "session": session, "guest_argv": command, "weight_n": weight,
               "initial_state_sha256": state_hash, "approved": 0, "physics_steps": 0,
               "first_measured_both_feet_above_5pct_bw_seq": None, "status": "STOP",
               "channel_exit": None}
    peer = None
    rows = []
    deadline = time.monotonic() + ARM_TIMEOUT_S
    try:
        with NativeSession(guest_command(runtime, command), session, arm, startup_timeout_s=20,
                           timeout_ns=HOST_TIMEOUT_NS) as peer:
            for seq in range(1, cycles + 1):
                remaining = int((deadline - time.monotonic()) * 1e9)
                if remaining <= 0:
                    raise GateStopped("arm run deadline")
                peer.host.timeout_ns = min(HOST_TIMEOUT_NS, remaining)
                row = one_interval(plant, cfg, peer, session, seq)
                log.write(json.dumps({"arm": arm, **row}, separators=(",", ":"), allow_nan=False) + "\n")
                rows.append(row)
                summary["physics_steps"] += row["physics_steps"]
                if row["status"] != "APPROVED":
                    raise GateStopped(row["reason"])
                summary["approved"] += 1
                if row["physics_steps"] != 4 or abs(row["after"]["sim_time_s"] - row["before"]["sim_time_s"] - 0.01) > 1e-10:
                    raise GateStopped("incorrect physics interval")
                feet = [row["before"][side] for side in ("left", "right")]
                if summary["first_measured_both_feet_above_5pct_bw_seq"] is None and all(
                        foot["contact"] and foot["normal_force_n"] >= 0.05 * weight for foot in feet):
                    summary["first_measured_both_feet_above_5pct_bw_seq"] = seq
        summary["status"] = "COMPLETE"
    except (OSError, ValueError, GateStopped, subprocess.SubprocessError) as error:
        summary["reason"] = str(error) if isinstance(error, GateStopped) else type(error).__name__
    if peer is not None:
        summary["channel_exit"] = peer.returncode
        if summary["channel_exit"] != 0 and summary["status"] == "COMPLETE":
            summary.update(status="FAIL", reason="SSH channel exited unsuccessfully")
    return summary, rows


def compare(rows):
    paired = []
    for full, masked in zip(*rows):
        if full["status"] != "APPROVED" or masked["status"] != "APPROVED":
            break
        a, b = full["after"], masked["after"]
        paired.append({"seq": full["decision"]["seq"],
                       "command": full["decision"]["command"] - masked["decision"]["command"],
                       "post_right_normal_n": a["right"]["normal_force_n"] - b["right"]["normal_force_n"],
                       "post_right_resultant_n": a["right"]["resultant_force_n"] - b["right"]["resultant_force_n"],
                       "post_left_ankle_rad": a["left"]["position_rad"] - b["left"]["position_rad"]})
    first = next((r for r in paired if abs(r["command"]) > 1e-12), None)
    peaks = {name: max(paired, key=lambda r: abs(r[name])) for name in
             ("command", "post_right_normal_n", "post_right_resultant_n", "post_left_ankle_rad")} if paired else {}
    return {"paired_approved_cycles": len(paired), "first_abs_command_difference_over_1e-12": first,
            "largest_absolute_difference_signed": {name: {"seq": row["seq"], "delta": row[name]} for name, row in peaks.items()},
            "difference_convention": "C minus C-ablation, post values at the end of the corresponding gated interval"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_output_directory", type=Path)
    parser.add_argument("--ssh-control-runtime", required=True)
    args = parser.parse_args()
    out = args.new_output_directory
    out.mkdir(parents=True, exist_ok=False)
    cfg = {**json.loads(authority.CONFIG.read_bytes()), **json.loads(authority.FREE_PITCH_CONFIG.read_bytes())}
    cycles = cfg["window_steps_inclusive"][1] // 4
    paths = {name: digest(ROOT / name) for name in INPUTS}
    paths[MODEL_XML.relative_to(ROOT).as_posix()] = digest(MODEL_XML)
    manifest = {"test": "native paired feedback smoke", "started_utc": datetime.now(timezone.utc).isoformat(),
                "branch": subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip(),
                "git_sha": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                "input_sha256": paths, "mujoco": mujoco.mj_versionString(),
                "command": [".venv/Scripts/python.exe", "-m", "experiments.native_feedback", *sys.argv[1:]],
                "guest_identity_evidence": "evidence/g0-a/20261129-native/deploy-184023.txt",
                "mode": "native QNX policy and supervisor, temporary private SSH, lockstep MuJoCo",
                "arms": list(ARMS), "planned_cycles_per_arm": cycles, "physics_steps_per_cycle": 4,
                "control_period_s": 0.01, "guest_watchdog_ms": 250, "host_watchdog_ms": HOST_TIMEOUT_NS // 1_000_000,
                "per_arm_watchdog_s": ARM_TIMEOUT_S, "conditioning": "G1 free pitch, zero root velocity offset",
                "envelope": "0.8 simulated body weight, right normal force", "tuning": "none"}
    save(out / "manifest.json", manifest)
    initial, problem = authority.condition(cfg, 0.0)
    result = {"status": "FAIL", "arms": [], "scope": "One initial state, one synthetic profile, fixed partial transfer."}
    rows = []
    with gzip.open(out / "cycles.jsonl.gz", "wt", encoding="utf-8") as log:
        if problem:
            result["reason"] = problem[1]
        else:
            for arm in ARMS:
                summary, samples = arm_run(arm, args.ssh_control_runtime, initial, cfg, cycles, log)
                result["arms"].append(summary)
                rows.append(samples)
            result["matched_initial_states"] = result["arms"][0]["initial_state_sha256"] == result["arms"][1]["initial_state_sha256"]
            result.update(compare(rows))
            if result["matched_initial_states"] and all(arm["status"] == "COMPLETE" for arm in result["arms"]):
                result["status"] = "MEASURED"
    exit_code = 0 if result["status"] == "MEASURED" else 1
    result["runner_exit"] = exit_code
    save(out / "result.json", result)
    manifest.update(ended_utc=datetime.now(timezone.utc).isoformat(), runner_exit=exit_code,
                    output_sha256={name: digest(out / name) for name in ("cycles.jsonl.gz", "result.json")})
    save(out / "manifest.json", manifest)
    print(json.dumps(result, indent=2))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
