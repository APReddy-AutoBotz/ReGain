"""Collect one native scheduling fixture invocation through a hash-qualified QNX guest runner."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys

from protocol.replay import frozen_request


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence/g2/20261129-close/scheduling"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frames(data):
    result = []
    while data:
        if len(data) < 4:
            raise ValueError("short frame header")
        size, = struct.unpack("!I", data[:4])
        if not 0 < size <= 2048 or len(data) < 4 + size:
            raise ValueError("invalid or short frame")
        result.append(json.loads(data[4:4+size]))
        data = data[4+size:]
    return result


def analyze(output):
    rows = [dict(x.split("=", 1) for x in line.split()) for line in output.decode().splitlines()
            if line.startswith("trial=")]
    cells = Counter(tuple(int(r[k]) for k in ("load", "fixed", "high", "hang")) for r in rows)
    times = {}
    for key in sorted(cells):
        selected = [r for r in rows if tuple(int(r[k]) for k in ("load", "fixed", "high", "hang")) == key]
        times[",".join(map(str, key))] = {
            "service_ns": [int(r["decision"]) - int(r["rx"]) for r in selected],
            "load_thread_cpu_fraction": [int(r["load_cpu"])/(int(r["to"]) - int(r["from"]))
                                         if int(r["to"]) > int(r["from"]) else None for r in selected],
            "passes": [int(r["pass"]) for r in selected],
        }
    return {"rows": len(rows), "passed": sum(int(r["pass"]) for r in rows),
            "cell_columns": ["load", "fixed", "higher_senders", "withheld"],
            "all_16_cells_have_3_repeats": len(cells) == 16 and set(cells.values()) == {3},
            "per_cell_samples": times}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("upload-probe", "smoke", "matrix", "upload-production", "production"))
    parser.add_argument("attempt", type=int)
    parser.add_argument("--runtime", required=True)
    args = parser.parse_args()
    if not 1 <= args.attempt <= 99:
        parser.error("attempt must be 1..99")
    production = args.action in ("production", "upload-production")
    elf = Path("build/qnx") / ("regain-loop-scheduled" if production else "scheduling_probe")
    files = [elf, Path("controller/qnx/supervisor_service.cpp"), Path("controller/qnx/supervisor_service.h"),
             Path("controller/supervision/guard.cpp"), Path("controller/supervision/guard.h"),
             Path("scripts/qnx-guest-probe.py"), Path("scripts/deploy-qnx-serial.py"),
             Path("experiments/native_scheduling.py"), EVIDENCE/"predeclared.md"]
    if production:
        files.extend(map(Path, ["controller/qnx/native_loop.cpp", "controller/qnx/observation_reader.cpp",
                                "controller/core/policy.cpp", "scripts/guest-serial-stream.py",
                                "protocol/fixtures/observation-v1.json"]))
    else:
        files.append(Path("controller/qnx/scheduling_probe.cpp"))
    outdir = EVIDENCE / f"{args.action}-{args.attempt:02}"
    outdir.mkdir(exist_ok=False)
    seconds = {"smoke":12, "matrix":240, "production":45}.get(args.action, 90)
    command = ["python3", "-B", "scripts/qnx-guest-probe.py", "--runtime", args.runtime, "--seconds", str(seconds)]
    frame = b""
    if args.action.startswith("upload"):
        command += ["upload", str(elf)]
    elif production:
        sample, frame = frozen_request()
        command += ["stdio", str(elf), sample["session_id"], "A", "500", "0.8"]
    else:
        command += ["run", str(elf), args.action]
    manifest = {
        "command": command, "branch": subprocess.check_output(["git","branch","--show-current"],text=True).strip(),
        "head": subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
        "sha256": {str(path.relative_to(ROOT) if path.is_absolute() else path): digest(ROOT/path) for path in files},
        "started_utc": datetime.now(timezone.utc).isoformat(),
    }
    if frame:
        manifest["framed_input_sha256"] = hashlib.sha256(frame).hexdigest()
    try:
        proc = subprocess.run(command, input=frame, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=seconds + 420)
        raw, err, code = proc.stdout, proc.stderr, proc.returncode
    except subprocess.TimeoutExpired as exc:
        raw, err, code = exc.stdout or b"", (exc.stderr or b"") + b"\ncollection deadline\n", 124
    manifest.update(exit_code=code, ended_utc=datetime.now(timezone.utc).isoformat())
    (outdir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    (outdir / "stderr.txt").write_bytes(err)
    if frame:
        (outdir / "frames.hex").write_text(raw.hex()+"\n")
        if not code:
            observed = frames(raw)
            (outdir / "frames.json").write_text(json.dumps(observed, indent=2) + "\n")
            decision = observed[-1]
            if len(observed)!=2 or observed[0].get("type")!="READY" or decision.get("type")!="DECISION" or decision.get("status")!="APPROVED":
                code = 1
    else:
        (outdir / "stdout.txt").write_bytes(raw)
    if args.action in ("smoke","matrix"):
        summary = analyze(raw)
        (outdir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
        if args.action == "matrix" and not (summary["all_16_cells_have_3_repeats"] and summary["passed"]==48):
            code=1
    print(f"{outdir.name} guest_exit={manifest['exit_code']} collection_exit={code}", flush=True)
    return code


if __name__ == "__main__":
    raise SystemExit(main())