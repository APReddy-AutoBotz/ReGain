"""Reconstruct the four recorded knee transfers, publishing poses only after exact readback."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments import above_knee_feasibility as runner
from experiments import above_knee_readback as reader
from studio.scene_pose import scene_frame, model_scale

ARMS = ("K1", "K2", "K3-1.0-0", "K3-1.5-0")
SOURCE = runner.CAL.parent
REFERENCE = runpy.run_path(str(Path(__file__).with_name("reconstruct-replay-poses.py")))["body_reference"]


def regenerate(dest):
    with (SOURCE/"analysis/per-run.csv").open(newline="") as stream:
        selected = {r["arm"]: r for r in csv.DictReader(stream) if r["scale"] == "1" and r["direction"] == "right-to-left"
                    and r["offset_m_s"] == "0.0" and r["profile"] == "nominal" and r["fault_cycle"] == "83" and r["arm"] in ARMS}
    archive = SOURCE/"matrix"
    sessions = {s["session_id"]: s for s in map(json.loads, (archive/"sessions.jsonl").read_text().splitlines())}
    source_trace = archive/sessions[selected["K1"]["session_id"]]["trace"]
    assert hashlib.sha256(source_trace.read_bytes()).hexdigest() == json.loads((SOURCE/"audit.json").read_bytes())["trace_sha256"][source_trace.name]
    wanted = {r["session_id"]: [] for r in selected.values()}
    with gzip.open(source_trace, "rt", newline="") as f:
        for row in csv.DictReader(f):
            if row["session_id"] in wanted:
                wanted[row["session_id"]].append(row)
    matrix = json.loads(runner.matched_host.MATRIX.read_bytes())
    cfg = dict(runner.matched_host.shape_config(matrix), right_normal_capacity_fraction_weight=1.0)
    setup = runner.condition(False, 1, "right-to-left", 0.0, cfg)
    capacity = json.loads(runner.CAL.read_bytes())["capacities_nm"][1]
    manifest = json.loads((archive/"manifest.json").read_bytes())
    sample = runner.sample
    payload = {"arms": {}, "step_s": 0.0025}
    checks = {}
    for arm in ARMS:
        record = selected[arm]
        sid = record["session_id"]
        session = sessions[sid]
        recorded = wanted[sid]
        frames, references = [], []
        reference_steps = {round(i * 1040 / 47) for i in range(48)} | {328, 329}

        def observe(p, step, command, drivers):
            row = sample(p, step, command, drivers)
            original = recorded[step]
            assert all(str(value) == original[name] for name, value in row.items()), (arm, step)
            frame = scene_frame(p)
            frame.update(step=step, knee_rad=float(original["knee_rad"]), torque_nm=float(original["knee_brake_nm"]),
                         slip_rad=float(original["slip_rad"]))
            frames.append(frame)
            if step in reference_steps:
                obs = p.observation(sid, step + 1, 1)
                references.append(dict(step=step, **REFERENCE(p, obs)))
            if step == 0:
                payload["model"] = model_scale(p)
            return row

        factor, delay = runner.FULL_ARMS[arm]
        identity = {k:session[k] for k in (*reader.FIELDS, "session_id", "trace")}
        with patch.object(runner, "sample", observe):
            rows, summary = runner.trial(arm, 1, identity, setup, cfg, matrix, capacity, factor, delay)
        assert len(frames) == len(recorded) == 1041 and summary == session, arm
        x = reader.columns(rows)
        if arm == "K1":
            active = x
        metrics = reader.measure(summary, x, active, manifest)
        actual = dict(**{k:identity[k] for k in reader.FIELDS}, session_id=sid, termination=summary["termination"], **metrics)
        assert {k:str(v) for k,v in actual.items()} == record, arm
        payload["arms"][arm] = dict(frames=frames, references=references, capacity_nm=factor*capacity)
        checks[arm] = dict(session=sid, initial_state=session["initial_state"], final_state=session["final_state"],
                           substep_rows_exact=len(recorded), csv_fields_exact=len(record), reference_frames=len(references))
    dest.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(payload, allow_nan=False, separators=(",", ":")).encode()
    with (dest/"poses.json.gz").open("xb") as f, gzip.GzipFile(filename="", fileobj=f, mode="wb", mtime=0) as gz:
        gz.write(raw)
    runner.save_json(dest/"pose-fidelity.json", dict(status="PASS", runs=checks,
                     poses_sha256=hashlib.sha256((dest/"poses.json.gz").read_bytes()).hexdigest()))
    print(json.dumps(checks, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("destination", type=Path)
    regenerate(ap.parse_args().destination)
