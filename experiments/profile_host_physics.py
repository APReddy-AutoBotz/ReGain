"""Profile the paced callback with actual recorded controls, independently of network delay."""
import argparse
from collections import defaultdict
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
from time import perf_counter_ns, thread_time_ns
from unittest.mock import patch

import mujoco

from experiments import authority
from experiments.matched_native import state_id
from experiments.paced_native import quantiles, read_rows
from experiments.transfer import TransferWalker, smooth_fraction
from studio.live import _restore, SCENARIO


def replay(rows, detailed):
    plant, _ = _restore(0)
    stages = defaultdict(list)
    samples = []
    step = 0
    sums = {}

    def measure(owner, key, label):
        original = getattr(owner, key)
        def wrapped(*args, **kwargs):
            before = perf_counter_ns()
            try:
                return original(*args, **kwargs)
            finally:
                sums[label] = sums.get(label, 0) + perf_counter_ns() - before
        return patch.object(owner, key, wrapped)

    with ExitStack() as stack:
        if detailed:
            for owner, key, label in (
                (TransferWalker, "step", "step_inclusive"), (TransferWalker, "drive", "drive"),
                (mujoco, "mj_step", "mj_step"), (mujoco, "mj_forward", "mj_forward"),
                (authority, "measure_step", "safety_measurement"), (authority, "abort_reason", "abort_checks"),
            ):
                stack.enter_context(measure(owner, key, label))
        for row in rows:
            sums = {}
            start = perf_counter_ns()
            before = plant.observation(row["before"]["session_id"], row["seq"], int(row["before"]["host_sent_monotonic_ns"]))
            observation_ns = perf_counter_ns() - start
            if before != row["before"]:
                raise ValueError(f"observation mismatch at sequence {row['seq']}")
            command = row["applied_ctrl"]
            cpu = thread_time_ns()
            begin = perf_counter_ns()
            for _ in range(4):
                step += 1
                plant.transfer_step(smooth_fraction(step, SCENARIO["transfer_steps"]), SCENARIO["flexion_rad"], command)
                if problem := authority.abort_reason(authority.measure_step(plant, step, command), SCENARIO):
                    raise ValueError(problem)
            wall = perf_counter_ns() - begin
            sums.update(host_physics=wall, callback_thread_cpu=thread_time_ns()-cpu, before_observation=observation_ns)
            after = row["after"]
            start = perf_counter_ns()
            actual = plant.observation(after["session_id"], after["seq"], int(after["host_sent_monotonic_ns"]))
            sums["after_observation"] = perf_counter_ns()-start
            if actual != after:
                raise ValueError(f"post-step observation mismatch at {row['seq']}")
            for key, duration in sums.items():
                stages[key].append(duration)
            samples.append(sums)
    return {"instrumented": detailed, "cycles": len(rows), "steps":step, "final_state":state_id(plant),
            "nearest_rank_ns": {k:quantiles(v) for k,v in stages.items()}, "cycles_ns":samples}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    source = Path("evidence/p1/20261201-tcp/paced-01/trial-01")
    rows = [r for r in read_rows(source) if r["status"] == "APPROVED"]
    report = {"mode":"HOST-ONLY replay of recorded native controls", "source":source.as_posix(),
              "source_sha256":hashlib.sha256((source/"slots.jsonl.gz").read_bytes()).hexdigest(),
              "runs":[replay(rows, detail) for detail in (False, True, True, False)]}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, allow_nan=False)
        stream.write("\n")
    print([(r["cycles"], r["nearest_rank_ns"]["host_physics"]["p50"],r["final_state"]) for r in report["runs"]])


if __name__ == "__main__":
    main()
