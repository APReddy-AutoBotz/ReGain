"""Recompute every frozen paced timing quantile using raw host clocks and native stage records."""

from collections import defaultdict
import gzip
import json
from math import ceil
from pathlib import Path
import sys


def verify_paced(folder):
    summary = json.loads((folder / "summary.json").read_bytes())
    pools = {"idle": defaultdict(list), "loaded": defaultdict(list)}
    stages = ("guest_decode_ns", "guest_register_guard_ns", "guest_policy_ns", "guest_proposal_guard_ns")
    groups = {}

    def verify_group(values, expected, label):
        if set(values) != set(expected):
            raise ValueError(f"{label} timing field names differ")
        for key, samples in values.items():
            ordered = sorted(samples)
            computed = {"n": len(ordered)}
            for name, fraction in (("p50", .5), ("p95", .95), ("p99", .99), ("max", 1)):
                computed[name] = ordered[ceil(fraction * len(ordered)) - 1]
            if computed != expected[key]:
                raise ValueError(f"{label}/{key} distribution differs")
        groups[label] = len(values)

    for filename in summary["trial_results"]:
        path = folder / filename
        trial = json.loads(path.read_bytes())
        condition = "loaded" if trial["loaded"] else "idle"
        guest = {}
        for line in (path.parent / "guest.stderr.txt").read_text(encoding="utf-8").splitlines():
            if line.startswith("PACE "):
                seq, *readings = map(int, line[5:].split(","))
                if seq in guest:
                    raise ValueError("Duplicate native timing frame")
                guest[seq] = readings
        values = defaultdict(list)
        previous = None
        with gzip.open(path.parent / "slots.jsonl.gz", "rt", encoding="utf-8") as stream:
            for row in map(json.loads, stream):
                if "seq" not in row:
                    continue
                planned = row["planned_qpc_ns"]
                released = row["release_qpc_ns"]
                approval = row["approval_qpc_ns"]
                finished = row["callback_end_qpc_ns"]
                reply = row["decision"]
                measured = {
                    "release_lateness_ns": released - planned,
                    "host_validated_rtt_ns": approval - row["request_qpc_ns"],
                    "host_cycle_from_release_ns": finished - planned,
                    "host_physics_ns": finished - approval,
                    "guest_service_ns": reply["decided_ns"] - reply["received_ns"],
                    **dict(zip(stages, guest.pop(row["seq"])[:4], strict=True)),
                }
                if previous is not None:
                    gap = released - previous["release_qpc_ns"]
                    measured["inter_attempt_release_ns"] = gap
                    measured["release_spacing_error_ns"] = abs(gap - (planned - previous["planned_qpc_ns"]))
                previous = row
                for key, value in measured.items():
                    if value != row[key]:
                        raise ValueError(f"{filename}/{row['seq']}/{key} duration differs")
                    values[key].append(value)
                    pools[condition][key].append(value)
        if guest:
            raise ValueError("Unaccounted native timing frames")
        verify_group(values, trial["metrics_ns"], path.parent.name)

    for name, pool in pools.items():
        verify_group(pool, summary["per_condition"][name]["metrics_ns"], name)
    return {"groups": groups, "distributions": sum(groups.values()),
            "rank_statistics_per_distribution": ["n", "p50", "p95", "p99", "maximum"]}


if __name__ == "__main__":
    print(json.dumps(verify_paced(Path(sys.argv[1])), sort_keys=True))
