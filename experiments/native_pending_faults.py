"""Check host STOP during a registered native observation and compare fresh real control sessions."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch
from uuid import uuid4

import mujoco

from experiments import authority
from experiments.native_authority import one_interval
from experiments.transfer import TransferWalker
from protocol.native_loop import NativeSession
from sim.g0_probe import integration_state


ROOT = Path(__file__).resolve().parents[1]


def stdio_command(runtime, elf, session, arm, weight, envelope=0.8):
    linux_prefix = [sys.executable]
    if os.name == "nt":
        mount = "/mnt/" + ROOT.drive[0].lower() + "/" + "/".join(ROOT.parts[1:])
        linux_prefix = ["wsl.exe", "-d", "Ubuntu", "--cd", mount, "--exec", "python3"]
    return [*linux_prefix, "-B", "scripts/qnx-guest-probe.py", "--runtime", runtime,
            "--seconds", "65", "stdio", Path(elf).resolve().relative_to(ROOT).as_posix(),
            session, arm, format(weight, ".17g"), str(envelope)]


def state_hash(plant):
    return hashlib.sha256(integration_state(plant).astype("<f8").tobytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=("policy-exit", "supervisor-exit", "policy-hang",
                                         "reset-active", "reset-passive"))
    parser.add_argument("elf", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--runtime", required=True)
    args = parser.parse_args()
    session = "g2-" + uuid4().hex
    arms = {"policy-exit": "A", "supervisor-exit": "B", "policy-hang": "C",
            "reset-active": "A", "reset-passive": "passive"}
    arm = arms[args.case]
    cfg = {**json.loads(authority.CONFIG.read_bytes()), **json.loads(authority.FREE_PITCH_CONFIG.read_bytes())}
    initial, failed = authority.condition(cfg, 0.0)
    if failed:
        raise RuntimeError("conditioning failed")
    plant = TransferWalker(free_pitch=True)
    mujoco.mj_setState(plant.model, plant.data, initial, mujoco.mjtState.mjSTATE_INTEGRATION)
    mujoco.mj_forward(plant.model, plant.data)
    cmd = stdio_command(args.runtime, args.elf, session, arm, float(plant.weight_n))
    fault = not args.case.startswith("reset-")
    report = {"case": args.case, "test": "T08" if fault else "T03/T08 fresh session",
              "recorded_utc": datetime.now(timezone.utc).isoformat(), "mode": "QNX native lockstep",
              "host_sha": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
              "elf_sha256": hashlib.sha256(args.elf.read_bytes()).hexdigest(),
              "mujoco": mujoco.mj_versionString(), "host_watchdog_ms": 25000, "guest_watchdog_ms": 250,
              "session": session, "initial_hash": state_hash(plant), "initial_time_s": plant.data.time,
              "status": "FAIL", "episodes": []}
    # The host budget covers the slow console diagnostic transfer. Guest deadline
    # enforcement and functional STOP are independent of this host transport budget.
    with args.output.open("x", encoding="utf-8") as out:
        try:
            with NativeSession(cmd, session, arm, startup_timeout_s=55, timeout_ns=25_000_000_000) as peer:
                report["ready"] = True
                with patch.object(plant, "transfer_step", wraps=plant.transfer_step) as steps:
                    for _ in range(2 if fault else 1):
                        report["episodes"].append(one_interval(plant, cfg, peer, session))
                    report.update(step_calls=steps.call_count, pending=peer.host.pending is not None,
                                  stopped_reason=peer.host.stopped_reason, next_seq=peer.host.seq)
            report.update(final_hash=state_hash(plant), final_time_s=plant.data.time)
            if fault:
                ok = (report["step_calls"] == 0 and report["initial_hash"] == report["final_hash"]
                      and report["initial_time_s"] == report["final_time_s"] and not report["pending"]
                      and report["next_seq"] == 1 and bool(report["stopped_reason"])
                      and all(e["status"] == "STOP" and e["reason"] == report["stopped_reason"]
                              for e in report["episodes"]))
            else:
                e = report["episodes"][0]
                ok = (e["status"] == "APPROVED" and report["step_calls"] == 4
                      and report["initial_hash"] != report["final_hash"] and not report["pending"]
                      and report["next_seq"] == 2 and not report["stopped_reason"])
            report["status"] = "PASS" if ok else "FAIL"
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
            report["error"] = str(exc)
        finally:
            json.dump(report, out, indent=2, allow_nan=False)
            out.write("\n")
    print(args.case, report["status"], "host_step_calls", report.get("step_calls"))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
