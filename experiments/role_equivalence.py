"""T26 on one transport, with an immediate stop and retained logs on a native interruption."""
import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import platform
import subprocess

from experiments import matched_native, release_equivalence
from experiments.g3_transport import V2_FREEZE


def host_manifest(owner_condition):
    return {"owner_report":owner_condition, "recorded_at_utc":datetime.now(timezone.utc).isoformat(),
            "os":platform.platform(), "logical_processors":os.cpu_count(), "python":platform.python_version(),
            "other_project_measurements":"none scheduled concurrently"}


def run(directory, transport, owner_condition):
    try:
        if not matched_native.run(directory, V2_FREEZE, transport, host_conditions=host_manifest(owner_condition)):
            return 1
        matched_native.dump(directory / "equivalence.json", release_equivalence.verify(directory))
    except Exception as exc:
        if directory.exists():
            matched_native.dump(directory / "execution-error.json", {"exception":type(exc).__name__,"message":str(exc)})
        raise
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("destination",type=Path)
    ap.add_argument("--transport",choices=("tcp","stdio"),required=True)
    ap.add_argument("--owner-condition",required=True)
    args=ap.parse_args()
    raise SystemExit(run(args.destination.resolve(),args.transport,args.owner_condition))
