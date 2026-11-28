"""Read back a matched run, verify command ownership and reconstruct trial measurements."""

import argparse
import csv
import gzip
from itertools import groupby
import json
import math
from pathlib import Path

from experiments.matched_host import MATRIX, shape_config


def require(condition, message):
    if not condition:
        raise ValueError(message)


def audit(directory):
    matrix = json.loads(MATRIX.read_bytes())
    config = shape_config(matrix)
    run = json.loads((directory / "results.json").read_bytes())
    manifest = json.loads((directory / "manifest.json").read_bytes())
    by_session = {t["session_id"]: t for t in run["trials"]}
    require(len(by_session) == len(run["trials"]), "duplicate trial")
    dt = manifest["model"]["physics_step_s"]
    period = dt * matrix["physics_steps_per_control"]
    counts = {"trials": 0, "physics_rows": 0, "approved": 0, "stopped": 0, "conditioning_approvals": 0}
    with gzip.open(directory / "conditioning.jsonl.gz", "rt", encoding="utf-8") as setup:
        for line in setup:
            msg = json.loads(line)
            if msg["status"] == "APPROVED":
                require(msg["approved_command"] == 0, "nonzero approved initialization")
                counts["conditioning_approvals"] += 1
            else:
                require(msg["last_step"] < msg["first_step"], "unapproved initialization advance")
    with (gzip.open(directory / "requests.jsonl.gz", "rt", encoding="utf-8") as log,
          gzip.open(directory / "physics.csv.gz", "rt", newline="", encoding="utf-8") as physics):
        requests = groupby((json.loads(line) for line in log), key=lambda r: r["session_id"])
        next_requests = next(requests, None)
        visited = set()
        for session, group in groupby(csv.DictReader(physics), key=lambda r: r["session_id"]):
            require(session in by_session and session not in visited, "unexpected physics identity")
            visited.add(session)
            summary = by_session[session]
            rows = list(group)
            reqs = []
            if next_requests and next_requests[0] == session:
                reqs = list(next_requests[1])
                next_requests = next(requests, None)
            commands = []
            next_step = 1
            for seq, msg in enumerate(reqs, 1):
                require(msg["seq"] == seq and msg["observation"]["seq"] == seq, "invalid request sequence")
                require(msg["observation"]["session_id"] == session, "wrong observed session")
                require(msg["first_step"] == next_step, "gap in requested interval")
                if msg["status"] != "APPROVED":
                    require(msg["last_step"] == next_step - 1 and seq == len(reqs), "advanced after STOP")
                    counts["stopped"] += 1
                    continue
                ctrl = msg["approved_command"]
                require(abs(ctrl) <= matrix["max_abs_command"], "control bound exceeded")
                previous = commands[-1] if commands else 0.0
                require(abs(ctrl - previous) <= matrix["slew_limit_per_s"] * period + 1e-12, "slew bound exceeded")
                require(0 < msg["last_step"] - next_step + 1 <= matrix["physics_steps_per_control"], "bad substep count")
                for index in range(next_step, msg["last_step"] + 1):
                    require(int(rows[index]["step"]) == index and float(rows[index]["left_ctrl"]) == ctrl,
                            "actual command differs from approval")
                commands.append(ctrl)
                next_step = msg["last_step"] + 1
            require(len(rows) == next_step and len(rows) == summary["samples"], "unaccounted physics advance")
            require(summary["attempted"] == len(reqs) and summary["approved"] == len(commands), "missing request")
            window = [r for r in rows if config["window_steps_inclusive"][0] <= int(r["step"]) <= config["window_steps_inclusive"][1]]
            finite_window = [r for r in window if all(math.isfinite(float(r[k])) for k in ("right_fx_n", "right_fy_n", "right_fz_n"))]
            if finite_window:
                peak = max(math.hypot(*(float(r[f"right_f{axis}_n"]) for axis in "xyz")) for r in finite_window)
                excess = [max(0, float(r["right_fz_n"]) - summary["envelope_n"]) for r in finite_window]
                expected = {"right_peak_resultant_n": peak, "normal_excess_integral_n_s": sum(excess) * dt,
                            "normal_excess_duration_s": sum(v > 0.0 for v in excess) * dt}
                for name, value in expected.items():
                    require(math.isclose(value, summary[name], abs_tol=1e-8, rel_tol=0), f"{session}: {name}")
            counts["approved"] += len(commands)
            counts["physics_rows"] += len(rows)
        require(visited == by_session.keys() and next_requests is None, "missing or extra trial")
    counts["trials"] = len(visited)
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_directory", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.run_directory), indent=2))
