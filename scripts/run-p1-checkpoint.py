"""Run T22 from a retained revision, including the recorder fix for early P1 revisions."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np


def encode(value):
    if isinstance(value, np.generic):
        return value.item()
    raise TypeError(type(value).__name__)


def dump(path, value):
    path.write_text(json.dumps(value, default=encode, allow_nan=False, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--transport", choices=("stdio", "tcp"), default="stdio")
    args = parser.parse_args()
    # This script may run from outside the retained worktree. Import its actual
    # measurement and validation code, and keep every closed session's receipt.
    sys.path.insert(0, str(Path.cwd()))
    from experiments import matched_native, release_equivalence
    from experiments.g3_transport import P1_FREEZE
    original = matched_native.run_session
    folder = args.destination.resolve()

    def record(*a, **kw):
        session = original(*a, **kw)
        with (folder / "sessions.jsonl").open("a", encoding="utf-8") as out:
            out.write(json.dumps(session, default=encode, allow_nan=False) + "\n")
        return session

    matched_native.dump = dump
    matched_native.run_session = record
    options = {} if args.transport == "stdio" else {"transport": args.transport}
    ok = matched_native.run(folder, P1_FREEZE, **options)
    dump(folder / "recorder.json", {"script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
         "transport": args.transport, "matrix_passed": bool(ok),
         "serialization": "NumPy scalars converted to Python scalars only at JSON output"})
    if not ok:
        return 1
    result = release_equivalence.verify(folder)
    dump(folder / "equivalence.json", result)
    print(json.dumps(result), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
