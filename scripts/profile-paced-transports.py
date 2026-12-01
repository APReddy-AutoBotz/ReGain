"""Unscored within-host SSH/TCP comparison using one pinned paced executable."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
from experiments import paced_native
from experiments.g3_transport import native_command


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    args.destination.mkdir(parents=True, exist_ok=False)
    settings = json.loads(Path("experiments/paced-v2.json").read_bytes())
    settings["id"] = "unscored-host-profile"
    settings["chronological_load"] = [False] * 4
    summary = []
    def launch(*args, **options):
        return native_command(*args, **{**options, "p1": True})
    with patch.object(paced_native, "native_command", launch):
        for i, transport in enumerate(("stdio", "tcp", "tcp", "stdio"), 1):
            settings["transport"] = transport
            result = paced_native.trial(i, args.destination / f"trial-{i:02}", settings)
            summary.append({"transport":transport, "session":result["session"], "approved":result["approved"],
                            "startup_failure":result["startup_failure"], "qualified":result["condition_qualified"],
                            "host_physics_ns":result["metrics_ns"]["host_physics_ns"],
                            "round_trip_ns":result["metrics_ns"]["host_validated_rtt_ns"]})
    (args.destination / "comparison.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    return 0 if all(r["approved"] and r["qualified"] for r in summary) else 1


if __name__ == "__main__":
    sys.exit(main())
