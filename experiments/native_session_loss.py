"""Native controller loss after READY, before the first virtual command (T08)."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import time
from unittest.mock import patch
from uuid import uuid4

import mujoco

from experiments import authority
from experiments.native_authority import one_interval
from experiments.transfer import TransferWalker
from protocol.native_loop import NativeSession
from protocol.observation import encode_observation
from protocol.qnx_ssh_session import guest_command
from sim.g0_probe import integration_state


def state_hash(plant):
    state = integration_state(plant).astype("<f8").tobytes()
    return hashlib.sha256(state).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new evidence JSON file")
    parser.add_argument("--ssh-control-runtime", required=True)
    args = parser.parse_args()
    config = {**json.loads(authority.CONFIG.read_bytes()), **json.loads(authority.FREE_PITCH_CONFIG.read_bytes())}
    plant = TransferWalker(free_pitch=True)
    session = "loss-" + uuid4().hex
    # Validate the ordinary first-cycle sensor frame before any fault injection.
    encode_observation(plant.observation(session, 1, time.monotonic_ns()))
    cmd = guest_command(args.ssh_control_runtime, ["regain-loop", session, "A", format(plant.weight_n, ".17g"), "0.8"])
    report = {
        "test": "T08 disposable native process loss between READY and first observation",
        "recorded_utc": datetime.now(timezone.utc).isoformat(), "session": session,
        "checkout": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "mujoco": mujoco.mj_versionString(), "host_timeout_ns": 1000000000,
        "guest_process_lifetime_s": 45, "ready_validated": False, "status": "FAIL",
        "before_state_sha256": state_hash(plant), "before_time_s": float(plant.data.time),
    }
    with args.output.open("x", encoding="utf-8") as out:
        try:
            with NativeSession(cmd, session, "A", startup_timeout_s=20, timeout_ns=report["host_timeout_ns"]) as peer:
                report["ready_validated"] = True
                started = time.monotonic_ns()
                # Observe only our own subprocess handle. The guest's three disposable
                # roles have their own alarm(45). The host sends no termination signal.
                report["transport_exit_after_ready"] = peer._proc.wait(timeout=65)
                report["ready_to_exit_host_ns"] = time.monotonic_ns() - started
                with patch.object(plant, "transfer_step", wraps=plant.transfer_step) as steps:
                    attempts = []
                    for attempt in range(2):
                        episode = one_interval(plant, config, peer, session)
                        attempts.append({key: episode[key] for key in ("status", "reason", "physics_steps") if key in episode})
                    report.update(attempts=attempts, step_calls=steps.call_count,
                                  stopped_reason=peer.host.stopped_reason, next_seq=peer.host.seq,
                                  pending=peer.host.pending is not None)
                report.update(after_state_sha256=state_hash(plant), after_time_s=float(plant.data.time))
                stopped = all(a["status"] == "STOP" and a.get("reason") == peer.host.stopped_reason and
                              a["physics_steps"] == 0 for a in attempts)
                if (report["transport_exit_after_ready"] != 0 and stopped and peer.host.stopped_reason and
                        report["step_calls"] == 0 and peer.host.seq == 1 and peer.host.pending is None and
                        report["before_state_sha256"] == report["after_state_sha256"] and
                        report["before_time_s"] == report["after_time_s"]):
                    report["status"] = "PASS"
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
            report["error"] = type(exc).__name__
        finally:
            json.dump(report, out, indent=2, allow_nan=False)
            out.write("\n")
    print(report["status"], args.output)
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
