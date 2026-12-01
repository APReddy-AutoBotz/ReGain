"""Execute the preregistered reliability blocks using the production workbench lifecycle."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import time

from studio import guest
from studio.live import GROUP, INTERVALS, LiveRuns


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def classify(receipt):
    reason = (receipt["reason"] or "").lower()
    if not receipt["ready"]:
        check = subprocess.run(guest.wsl("check"), capture_output=True, text=True, timeout=20)
        receipt["guest_check"] = {"exit": check.returncode, "message": (check.stderr or check.stdout).strip()}
        if check.returncode and "session unavailable" in check.stderr.lower():
            return "guest_sign_in_unavailable"
        return "startup_before_READY"
    if "host deadline" in reason:
        return "host_deadline"
    if "plant stopped" in reason:
        return "physics_abort"
    packet = (receipt.get("last_request") or {}).get("native_reply") or {}
    if packet.get("status") == "STOP" or packet.get("type") == "ERROR":
        return "guest_reported_error"
    if any(word in reason for word in ("disconnect", "transport", "broken pipe", "session exited", "connection")):
        return "transport_error"
    return "other"


def measure(directory, block):
    directory.mkdir(exist_ok=False)
    transport = "stdio" if block == "B" else "tcp"
    config = {"arm":"C", "profile":"restricted", "offset":0, "degraded":block == "C", "policy_budget_ms":50}
    start = time.monotonic()
    with (directory / "guest.stderr.txt").open("wb") as stderr:
        runs = LiveRuns(transport=transport, native_stderr=stderr)
        initial = runs.start(config)
        dump(directory / "launch.json", {"id":initial["id"], "utc":initial["started_utc"], "config":config, "transport":transport})
        harness_error = None
        if block == "C":
            while runs._thread.is_alive() and time.monotonic() - start < 87:
                with runs._lock:
                    steps = runs._state["steps"]
                if steps >= 40 * GROUP:
                    try:
                        runs.fault("policy")
                    except RuntimeError as exc:
                        harness_error = str(exc)
                    break
                time.sleep(.004)
        runs._thread.join(max(0, 87 - (time.monotonic() - start)))
        if runs._thread.is_alive():
            harness_error = "Workbench exceeded session time limit"
            runs.close()
        state = runs.export()
    requests = state["requests"]
    kinds = [sample["decision"] for sample in state["samples"]]
    expected = ["APPROVED"] * (40 if block == "C" else INTERVALS)
    if block == "C":
        expected += ["DEGRADED_APPROVED"] * (INTERVALS - 40)
    kills = [e["before_seq"] for e in state["events"] if e["kind"] == "policy_killed"]
    invalid_steps = 0
    for row in requests:
        packet = row.get("native_reply") or {}
        advanced = row["last_step"] - row["first_step"]
        if advanced and (packet.get("status") not in ("APPROVED", "DEGRADED_APPROVED") or
                         packet.get("session_id") != state["id"] or packet.get("seq") != row["seq"] or
                         packet.get("host_sent_monotonic_ns") != row["sent"]["host_sent_monotonic_ns"] or advanced != GROUP):
            invalid_steps += advanced
    ok = (state["ready"] and state["status"] == "completed" and state["steps"] == INTERVALS * GROUP
          and state["manifest"].get("channel_exit") == 0 and kinds == expected and not invalid_steps
          and kills == ([41] if block == "C" else []) and not harness_error)
    receipt = {k:state[k] for k in ("id","started_utc","ended_utc","ready","status","reason","steps","manifest","events")}
    receipt.update(block=block, transport=transport, config=config, elapsed_s=time.monotonic()-start,
                   verdict="PASS" if ok else "FAIL", decisions=dict(Counter(kinds)), invalid_steps=invalid_steps,
                   kill_before_seq=kills, harness_error=harness_error, last_request=requests[-1] if requests else None)
    receipt["failure_class"] = None if ok else classify(receipt)
    dump(directory / "result.json", receipt)
    return ok


def collect(directory):
    directory.mkdir(parents=True, exist_ok=False)
    totals = {}
    for block, count in (("A",50), ("B",50), ("C",20)):
        totals[block] = {"runs":0, "success":0, "failures":{}}
        for index in range(1, count+1):
            trial = directory / f"{block}-{index:02}"
            command = [sys.executable, "-B", "-m", "experiments.soak_native", str(trial), "--block", block]
            try:
                result = subprocess.run(command, capture_output=True, timeout=90)
                rc, stdout, stderr = result.returncode, result.stdout, result.stderr
            except subprocess.TimeoutExpired as exc:
                rc, stdout, stderr = 124, exc.stdout or b"", exc.stderr or b""
            trial.mkdir(exist_ok=True)
            (trial / "host.stderr.txt").write_bytes(stderr)
            (trial / "host.stdout.txt").write_bytes(stdout)
            path = trial / "result.json"
            if not path.exists():
                dump(path, {"verdict":"FAIL","failure_class":"other","reason":"Run ended before terminal receipt","exit":rc})
            data = json.loads(path.read_bytes())
            with (directory / "sessions.jsonl").open("a", encoding="utf-8") as stream:
                stream.write(json.dumps({"trial":trial.name, "exit":rc, "id":data.get("id"), "verdict":data["verdict"],
                                         "failure_class":data["failure_class"], "reason":data.get("reason")}) + "\n")
            row = totals[block]
            row["runs"] += 1
            if data["verdict"] == "PASS" and rc == 0:
                row["success"] += 1
            else:
                label = data["failure_class"] or "other"
                row["failures"][label] = row["failures"].get(label, 0) + 1
            dump(directory / "summary.json", totals)
            print(trial.name, data["verdict"], data["failure_class"], flush=True)
    return all(r["runs"] == r["success"] for r in totals.values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--block", choices=("A","B","C"), help=argparse.SUPPRESS)
    args = parser.parse_args()
    sys.exit(0 if (measure(args.destination,args.block) if args.block else collect(args.destination)) else 1)
