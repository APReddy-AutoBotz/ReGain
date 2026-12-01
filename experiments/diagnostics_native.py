"""T19. Reconcile live status with host receipts and finish a G3 cell after diagnostic loss."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess
import tempfile
import time

from experiments.g3_transport import native_command
from experiments.matched_native import RecordingSession, dump, state_id
from experiments.transfer import smooth_fraction
from protocol.diag_guest import SESSION
from protocol.qnx_ssh_session import guest_command
from studio.live import MATCHED, SCENARIO, _restore


def command(action, *args):
    return guest_command("qsti-20261128-a", [])[:-3] + ["-m", "protocol.diag_guest", action, *args]


def fields(text):
    return dict(pair.split("=", 1) for pair in text.split())


def run(pid):
    reference, = (t for t in json.loads((MATCHED / "results.json").read_bytes())["trials"]
                  if t["arm"] == "C" and t["profile"] == "restricted" and t["offset_m_s"] == 0 and t["repeat"] == 1)
    with gzip.open(MATCHED/"requests.jsonl.gz", "rt") as stream:
        expected = [float(r["approved_command"]).hex() for r in map(json.loads, stream)
                    if r["session_id"] == reference["session_id"]]
    plant, _ = _restore(0)
    received = {}
    actual = []
    check = {}
    step = 0
    cmd = native_command(SESSION, "C", float(plant.weight_n), .8, p1=True, diagnostics=True)
    stress = None
    with tempfile.TemporaryFile() as transcript, tempfile.TemporaryFile() as native_log:
        try:
            with RecordingSession(cmd, SESSION, "C", startup_timeout_s=20, stderr=native_log) as peer:
                for seq in range(1, 261):
                    def advance(value):
                        nonlocal step
                        actual.append(float(value).hex())
                        for _ in range(4):
                            step += 1
                            plant.transfer_step(smooth_fraction(step, SCENARIO["transfer_steps"]), SCENARIO["flexion_rad"], value)
                    obs = plant.observation(SESSION, seq, time.monotonic_ns())
                    reply = peer.cycle(obs, advance)
                    received[seq] = reply.decided_ns
                    if seq == 20:
                        before = subprocess.check_output(command("read"), text=True, timeout=8)
                        check["access"] = subprocess.check_output(command("access"), text=True, timeout=8).strip()
                        after = subprocess.check_output(command("read"), text=True, timeout=8)
                        check["unchanged_after_refusals"] = before == after
                        check["snapshot"] = fields(before)
                        stress = subprocess.Popen(command("loop"), stdout=transcript, stderr=subprocess.DEVNULL)
                    if seq == 170:
                        subprocess.run(command("terminate", "--pid", str(pid)), check=True, timeout=8)
                        check["path_gone"] = subprocess.run(command("read"), capture_output=True, timeout=8).returncode != 0
        finally:
            if stress:
                try:
                    stress.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    stress.kill()
                    stress.wait()
        transcript.seek(0)
        samples = [fields(line.decode()) for line in transcript if line.startswith(b"generation=")]
        native_log.seek(0)
        readback = next(line.decode().strip() for line in native_log if line.startswith(b"service_decision"))
    snap = check["snapshot"]
    reads = [snap, *samples]
    aligned = all(r["generation"] == "1" and r["state"] == "ACTIVE" and r["reason"] == "0" and
                  r["approved"] == r["seq"] and r["degraded"] == r["stopped"] == "0" and
                  int(r["guest_ns"]) == received[int(r["seq"])] and
                  f"assigned={r['assigned']} effective={r['effective']}" in readback for r in reads)
    ok = (peer.returncode == 0 and check["unchanged_after_refusals"] and check["path_gone"] and aligned
          and actual == expected and len(actual) == 260 and state_id(plant) == reference["final_state_sha256"]
          and snap["seq"] == "20" and any(int(r["seq"]) > 20 for r in samples))
    return {**check, "status": "PASS" if ok else "FAIL", "session": SESSION, "priority_readback": readback,
            "reader_samples": samples, "aligned": aligned, "bit_identical_commands": actual == expected,
            "steps": step, "final_state_sha256": state_id(plant), "channel_exit": peer.returncode}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--diag-pid", required=True, type=int)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    try:
        result = run(args.diag_pid)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        result = {"status": "FAIL", "error": str(exc)}
    dump(args.output, result)
    print(result["status"], result.get("error", ""))
    raise SystemExit(result["status"] != "PASS")
