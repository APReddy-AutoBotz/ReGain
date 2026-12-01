"""Replay identical measured inputs in one process, changing only Walker.drive."""
import argparse
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
from experiments.paced_native import read_rows
from experiments.profile_host_physics import replay
from sim.walker import Walker


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("p1_checkout", type=Path)
    ap.add_argument("output", type=Path)
    args = ap.parse_args()
    spec = spec_from_file_location("previous_walker", args.p1_checkout / "sim/walker.py")
    previous = module_from_spec(spec)
    spec.loader.exec_module(previous)
    functions = {"P1":previous.Walker.drive, "P1.1":Walker.drive}
    rows = [r for r in read_rows(Path("evidence/p1/20261201-tcp/paced-01/trial-01")) if r["status"] == "APPROVED"]
    order = ["P1","P1.1","P1.1","P1","P1.1","P1","P1","P1.1"]
    results = []
    for index, name in enumerate(order):
        with patch.object(Walker, "drive", functions[name]):
            result = replay(rows, detailed=index >= 4)
        results.append({"driver":name, **result})
    with args.output.open("x", encoding="utf-8") as f:
        json.dump(results, f, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main()
