"""T07 functional host step check with a hash-qualified, real QNX process and the G1 Walker."""

import argparse
from contextlib import nullcontext
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import uuid
from unittest.mock import patch

import mujoco

from experiments import authority
from experiments.native_authority import one_interval
from experiments.native_pending_faults import ROOT, state_hash, stdio_command
from experiments.transfer import TransferWalker
from protocol.native_loop import NativeSession


WIRE = ("version", "session", "skipped", "invalid_flag", "malformed_json", "nan", "negative_normal")
CANDIDATE = {"positive_bound": ("A", "BOUNDS"), "negative_bound": ("B", "BOUNDS"),
             "nonfinite_candidate": ("C", "BOUNDS"), "excess_slew": ("C-ablation", "SLEW")}


def negative_frame(frame, case):
    # Alter only the outgoing fixture bytes after the normal host gate registered its
    # real observation. The test leaves the live native parser/guard and host reply path intact.
    sample = json.loads(frame[4:])
    if case == "version":
        sample["version"] = 2
    elif case == "session":
        sample["session_id"] = "foreign-fixture"
    elif case == "skipped":
        sample["seq"] = 2
    elif case == "invalid_flag":
        sample["valid"] = False
    elif case == "nan":
        sample["torso_pitch_rad"] = float("nan")
    elif case == "negative_normal":
        sample["left"]["normal_force_n"] = -1
    body = b"{" if case == "malformed_json" else json.dumps(sample, separators=(",", ":")).encode()
    return struct.pack("!I", len(body)) + body


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=(*WIRE, *CANDIDATE, "fresh"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--runtime", required=True)
    args = parser.parse_args()
    bad_candidate = args.case in CANDIDATE
    elf = ROOT / "build/qnx" / ("regain-loop-bad-candidate" if bad_candidate else "regain-loop-scheduled")
    arm, expected = CANDIDATE.get(args.case, ("A", None))
    session = "t07-" + uuid.uuid4().hex
    cfg = {**json.loads(authority.CONFIG.read_bytes()), **json.loads(authority.FREE_PITCH_CONFIG.read_bytes())}
    initial, failed = authority.condition(cfg, 0.0)
    if failed:
        raise RuntimeError(f"conditioning failed: {failed[1]}")
    plant = TransferWalker(free_pitch=True)
    mujoco.mj_setState(plant.model, plant.data, initial, mujoco.mjtState.mjSTATE_INTEGRATION)
    mujoco.mj_forward(plant.model, plant.data)
    command = stdio_command(args.runtime, elf, session, arm, float(plant.weight_n))
    report = dict(test="T07", case=args.case, status="FAIL", session=session, guest_argv=command,
                  native_elf_sha256=hashlib.sha256(elf.read_bytes()).hexdigest(), host_sha=subprocess.check_output(
                      ["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
                  recorded_at_utc=datetime.now(timezone.utc).isoformat(), model_version=mujoco.mj_versionString(),
                  before_sha256=state_hash(plant), before_sim_s=plant.data.time,
                  host_watchdog_ms=25000, guest_watchdog_ms=250, ready=False, episodes=[])
    with args.output.open("x", encoding="utf-8") as out:
        try:
            with NativeSession(command, session, arm, startup_timeout_s=55, timeout_ns=25_000_000_000) as peer:
                report["ready"] = True
                standard_begin = peer.host.begin
                injector = patch.object(peer.host, "begin", lambda s: negative_frame(standard_begin(s), args.case)) if args.case in WIRE else nullcontext()
                with patch.object(plant, "transfer_step", wraps=plant.transfer_step) as step:
                    with injector:
                        report["episodes"].append(one_interval(plant, cfg, peer, session))
                    if args.case != "fresh":
                        report["episodes"].append(one_interval(plant, cfg, peer, session))
                    report.update(physics_steps=step.call_count, next_seq=peer.host.seq, stop=peer.host.stopped_reason,
                                  pending=peer.host.pending is not None)
            report.update(channel_exit=peer.returncode, after_sha256=state_hash(plant), after_sim_s=plant.data.time)
            ep = report["episodes"]
            if args.case == "fresh":
                ok = (report["physics_steps"] == 4 and report["before_sha256"] != report["after_sha256"]
                      and ep[0]["status"] == "APPROVED" and report["next_seq"] == 2 and not report["stop"])
            else:
                reason_ok = (report["stop"] == expected if bad_candidate else
                             report["stop"] in ("guest stream disconnected", "guest session exited"))
                ok = (report["physics_steps"] == 0 and report["before_sha256"] == report["after_sha256"]
                      and report["before_sim_s"] == report["after_sim_s"] and not report["pending"]
                      and report["next_seq"] == 1 and reason_ok and all(
                          e["status"] == "STOP" and e["reason"] == report["stop"] for e in ep))
            report["status"] = "PASS" if ok else "FAIL"
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
            report["error"] = str(exc)
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")
    print(args.case, report["status"], "steps", report.get("physics_steps"), "reason", report.get("stop"))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
