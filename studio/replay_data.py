"""Build a judge replay solely from archived files. No simulator or guest is needed."""
import csv
import gzip
import hashlib
import json
import math
from pathlib import Path


STAGE = "evidence/v2/20261201-stage-d"
MATCHED = f"{STAGE}/matched"
FAULTS = f"{STAGE}/faults"
DERIVED = "evidence/sprint/20261203-replay"
MATRIX = "experiments/matched-host-v1.json"
CONFIG = "experiments/authority-v1.json"
STATE = f"{MATCHED}/states/right-to-left-2-1.npy"
POSE_DIR = "evidence/final/20261204-poses"
POSE_ARCHIVE = f"{POSE_DIR}/poses.json.gz"
REPORT = f"{FAULTS}/physical-outcomes.md"
NATIVE_REVISION = "399fa824c392b0d982774f7af1fd89c42f5cc645"
DERIVED_REVISION = "59579e64754ad778ba050117d628c21c2eb33e9a"
REPOSITORY = "https://github.com/APReddy-AutoBotz/ReGain"
SIDES = ("left", "right")
PHYSICS_FIELDS = ("transfer_time_s", "left_fz_n", "right_fz_n", "support_x_n",
                  "left_resultant_n", "right_resultant_n")
FAULT_LABELS = {
    "kill-left": ("Left ankle controller stopped", "Left policy process killed"),
    "kill-right": ("Right ankle controller stopped", "Right policy process killed"),
    "kill-both": ("Both ankle controllers stopped", "Both policy processes killed"),
}


def json_file(root, path):
    return json.loads((root / path).read_bytes())


def frames_in(path):
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        yield from map(json.loads, stream)


def physics_in(path):
    with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            yield row.get("session_id"), {
                "step": int(row["step"]), **{key: float(row[key]) for key in PHYSICS_FIELDS}
            }


def extract_run(metrics, frames, rows, label, sources, window, envelope_fraction, reconstructed):
    """Pair pre-command observations with upcoming decisions. STOP contributes no substeps."""
    session = metrics["session_id"]
    if len(rows) != metrics["steps"] + 1 or any(i != r["step"] for i, r in enumerate(rows)):
        raise ValueError(f"{session}: incomplete or unordered physics file")
    if len(frames) != metrics["attempted"]:
        raise ValueError(f"{session}: incomplete frame file")
    next_step = 1
    cycles = []
    for seq, frame in enumerate(frames, start=1):
        obs = frame["observation"]
        if (frame["session_id"] != session or obs["session_id"] != session or frame["seq"] != seq
                or obs["seq"] != seq or frame["first_step"] != next_step):
            raise ValueError(f"{session}: misaligned frame {seq}")
        row = rows[next_step-1]
        cycle = {"seq": seq, "time_s": row["transfer_time_s"], "support_x_n": row["support_x_n"]}
        applied = frame["applied"]
        decision = frame["decision"]
        if decision and (decision["session_id"] != session or decision["seq"] != seq
                         or decision["host_sent_monotonic_ns"] != obs["host_sent_monotonic_ns"]):
            raise ValueError(f"{session}: foreign decision {seq}")
        for i, side in enumerate(SIDES):
            normal = obs[side]["normal_force_n"]
            if normal != row[f"{side}_fz_n"] or obs[side]["resultant_force_n"] != row[f"{side}_resultant_n"]:
                raise ValueError(f"{session}: {side} physical observation differs at {seq}")
            # A lost guest connection can end the host run without any native reply.
            joint = decision["joints"][side + "_ankle"] if decision else None
            if applied is not None and (joint is None or joint["command"] != applied[i]
                                        or joint["status"] not in ("APPROVED", "DEGRADED_APPROVED")):
                raise ValueError(f"{session}: command lacks approval at {seq}")
            cycle[f"{side}_normal_n"] = normal
            cycle[f"{side}_angle_rad"] = obs[side]["position_rad"]
            cycle[f"{side}_command"] = None if applied is None else applied[i]
            cycle[f"{side}_status"] = joint["status"] if joint else "NO_REPLY"
        if applied is None:
            if seq != len(frames) or frame["last_step"] != next_step-1:
                raise ValueError(f"{session}: physics advanced after STOP")
        elif not next_step <= frame["last_step"] <= metrics["steps"]:
            raise ValueError(f"{session}: invalid interval {seq}")
        next_step = frame["last_step"] + 1
        cycles.append(cycle)
    if next_step != len(rows):
        raise ValueError(f"{session}: trailing solver rows")

    scoring = [r for r in rows if window[0] <= r["step"] <= window[1]]
    peaks = {}
    for side in SIDES:
        for key, field in (("normal", "fz"), ("resultant", "resultant")):
            name = f"{side}_peak_{key}_n"
            peaks[name] = max((r[f"{side}_{field}_n"] for r in scoring), default=None)
            if peaks[name] != metrics[name]:
                raise ValueError(f"{session}: full-resolution {name} differs")
    support = [r["support_x_n"] for r in rows]
    rms = math.sqrt(math.fsum(x * x for x in support) / len(support))
    if not math.isclose(rms, metrics["rms_support_x_n"], rel_tol=3e-15):
        raise ValueError(f"{session}: full-resolution support differs")
    # Retain the published binary64 value after checking its independently evaluated RMS.
    peaks["rms_support_x_n"] = metrics["rms_support_x_n"]
    return {"label": label, "initial_state_sha256": metrics["initial_state_sha256"],
            "completed": metrics["completed"], "termination": metrics["termination"],
            "step_count": metrics["steps"], "observed_window_steps":
            [scoring[0]["step"], scoring[-1]["step"]] if scoring else None,
            "weight_n": metrics["weight_n"], "envelope_n": metrics["weight_n"] * envelope_fraction, "metrics": peaks,
            "support_reconstructed": reconstructed, "cycles": cycles, "sources": sources}


def comparison(runs, identifier, label, baseline, candidate, fault_label=None, action=None):
    source, target = runs[baseline], runs[candidate]
    first = next((c["seq"] for c in target["cycles"] if "DEGRADED_APPROVED" in
                  (c["left_status"], c["right_status"])), None)
    if first != action:
        raise ValueError(f"{candidate}: first degraded decision and recorded fault action differ")
    return {"id": identifier, "label": label, "baseline": baseline, "comparison": candidate,
            "matched": source["initial_state_sha256"] == target["initial_state_sha256"],
            "fault_cycle": first, "fault_label": fault_label,
            "sources": sorted(set(source["sources"] + target["sources"]))}


def selected_trials(root):
    trials = [t for t in json_file(root, f"{MATCHED}/results.json")["trials"] if t["repeat"] == 1 and
              t["direction"] == "right-to-left" and t["offset_m_s"] == 0 and t["arm"] in ("X2", "L2")]
    if len(trials) != 2 or {t["arm"] for t in trials} != {"X2", "L2"}:
        raise ValueError("Expected one reference and one X2 in the same zero-offset block")
    return trials


def matched_frames(root, sessions):
    frames = {session: [] for session in sessions}
    for frame in frames_in(root / MATCHED / "cycles.jsonl.gz"):
        if frame["session_id"] in frames:
            frames[frame["session_id"]].append(frame)
    return frames


def attach_poses(root, runs, sources):
    raw = (root / POSE_ARCHIVE).read_bytes()
    archive = json.loads(gzip.decompress(raw))
    if archive["mujoco"] != "3.3.7" or archive["runs"].keys() != runs.keys():
        raise ValueError("Pose archive engine or sessions differ")
    for path, expected in archive["native_sha256"].items():
        if sources[path]["sha256"] != expected:
            raise ValueError(f"Pose archive refers to a different native artifact: {path}")
    for session, run in runs.items():
        for cycle, frame in zip(run["cycles"], archive["runs"][session], strict=True):
            if cycle["seq"] != frame["seq"] or cycle["support_x_n"] != frame["support"]:
                raise ValueError(f"{session}: pose and recorded cycle differ at {cycle['seq']}")
            for side in SIDES:
                if frame["contacts"][side]["force"][2] != cycle[side + "_normal_n"]:
                    raise ValueError(f"{session}: pose and {side} contact differ at {cycle['seq']}")
            cycle.update(pose=frame["pose"], contacts=frame["contacts"])
    return {"mujoco": archive["mujoco"], "source": POSE_ARCHIVE, "sha256": hashlib.sha256(raw).hexdigest()}


def build_replay(root: Path):
    root = Path(root)
    window = json_file(root, CONFIG)["window_steps_inclusive"]
    fraction = json_file(root, MATRIX)["right_normal_envelope_fraction"]["restricted"]
    trial_file = f"{MATCHED}/results.json"
    trials = selected_trials(root)
    ids = {t["arm"]: t["session_id"] for t in trials}
    frame_file = f"{MATCHED}/cycles.jsonl.gz"
    row_file = f"{MATCHED}/substeps.csv.gz"
    frames = matched_frames(root, ids.values())
    rows = {session: [] for session in ids.values()}
    for session, row in physics_in(root / row_file):
        if session in rows:
            rows[session].append(row)
    common = [CONFIG, MATRIX, STATE]
    runs = {}
    for t in trials:
        session = t["session_id"]
        runs[session] = extract_run(t, frames[session], rows[session],
                                    {"X2": "Unfaulted X2", "L2": "Local control (L2)"}[t["arm"]],
                                    [*common, trial_file, frame_file, row_file, REPORT],
                                    window, fraction, False)
    presets = []
    for case, (label, fault_label) in FAULT_LABELS.items():
        session = f"two-f-{case}-1"
        trial = f"{FAULTS}/{session}.json"
        frame_path = f"{FAULTS}/{session}.jsonl.gz"
        solver_path = f"{DERIVED}/{session}-substeps.csv.gz"
        recorded = json_file(root, trial)
        runs[session] = extract_run(recorded["metrics"], list(frames_in(root / frame_path)),
                                    [row for _, row in physics_in(root / solver_path)], label,
                                    [*common, trial, frame_path, solver_path, REPORT],
                                    window, fraction, True)
        action, = (entry["seq"] for entry in recorded["actions"]
                   if entry["action"] == case and entry["acknowledged"])
        presets.append(comparison(runs, case, label, ids["X2"], session, fault_label, action))
    presets.append(comparison(runs, "tradeoff", "Lower peak, more support", ids["L2"], ids["X2"]))
    sources = {}
    for path in sorted({p for r in runs.values() for p in r["sources"]}):
        raw = (root / path).read_bytes()
        # Git checkouts may translate Markdown line endings. Hash the published LF blob.
        if path.endswith(".md"):
            raw = raw.replace(b"\r\n", b"\n")
        revision = DERIVED_REVISION if path.startswith(DERIVED + "/") else NATIVE_REVISION
        sources[path] = {"sha256": hashlib.sha256(raw).hexdigest(),
                         "url": f"{REPOSITORY}/blob/{revision}/{path}"}
    pose_source = attach_poses(root, runs, sources)
    scale = json_file(root, "evidence/final/20261204-polish/model-scale.json")
    model = scale["model"]
    xml = (root / scale["source"]).read_bytes().replace(b"\r\n", b"\n")
    if (hashlib.sha256(xml).hexdigest() != scale["sha256"] or scale["mujoco"] != pose_source["mujoco"]
            or model["mass_kg"] * model["gravity_m_s2"] != model["weight_n"]
            or any(r["weight_n"] != model["weight_n"] for r in runs.values())):
        raise ValueError("Model scale does not match the native runs and reconstructed poses")
    return {"runs": runs, "presets": presets, "sources": sources, "window_steps": window,
            "pose_source": pose_source, "model": model}
