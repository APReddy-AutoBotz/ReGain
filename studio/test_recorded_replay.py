"""T30 and T31 compare both published representations directly with native artifacts."""
import ast
import csv
import gzip
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import struct
import unittest

from studio import replay_data

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "evidence/v2/20261201-stage-d"
SUPPORT = ROOT / "evidence/sprint/20261203-replay"


class EmbeddedReplay(HTMLParser):
    def __init__(self):
        super().__init__()
        self.reading = False
        self.blocks = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "script" and attributes.get("id") == "replay-data":
            if attributes.get("type") != "application/json":
                raise ValueError("Replay script must be data")
            self.reading = True

    def handle_endtag(self, tag):
        if tag == "script":
            self.reading = False

    def handle_data(self, data):
        if self.reading:
            self.blocks.append(json.loads(data))


def recorded_frames(path):
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        yield from map(json.loads, stream)


def solver_rows(path):
    with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
        yield from csv.DictReader(stream)


class RecordedReplayTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.generated = replay_data.build_replay(ROOT)
        matched = STAGE / "matched"
        trials = json.loads((matched / "results.json").read_bytes())["trials"]
        selected = [t for t in trials if (t["direction"], t["offset_m_s"], t["repeat"]) ==
                    ("right-to-left", 0, 1) and t["arm"] in ("L2", "X2")]
        cls.metrics = {t["session_id"]: t for t in selected}
        cls.frames = {s: [] for s in cls.metrics}
        cls.physics = {s: {} for s in cls.metrics}
        for frame in recorded_frames(matched / "cycles.jsonl.gz"):
            if frame["session_id"] in cls.metrics:
                cls.frames[frame["session_id"]].append(frame)
        for row in solver_rows(matched / "substeps.csv.gz"):
            if row["session_id"] in cls.metrics:
                cls.physics[row["session_id"]][int(row["step"])] = row
        for side in ("left", "right", "both"):
            session = f"two-f-kill-{side}-1"
            cls.metrics[session] = json.loads((STAGE / "faults" / (session+".json")).read_bytes())["metrics"]
            cls.frames[session] = list(recorded_frames(STAGE / "faults" / (session+".jsonl.gz")))
            cls.physics[session] = {int(r["step"]): r for r in solver_rows(SUPPORT / (session+"-substeps.csv.gz"))}
        document = (STAGE / "faults/physical-outcomes.md").read_text(encoding="utf-8")
        cls.printed = {}
        for line in document.splitlines():
            if line.startswith("| "):
                cells = [c.strip() for c in line.strip("|").split("|")]
                cls.printed[cells[0]] = cells[3:5]

    def check_fidelity(self, page):
        self.assertEqual(set(page["runs"]), set(self.metrics))
        self.assertEqual([p["id"] for p in page["presets"]], ["kill-left", "kill-right", "kill-both", "tradeoff"])
        initial = next(t["initial_state_sha256"] for t in self.metrics.values() if t["arm"] == "L2")
        for session, saved in self.metrics.items():
            run = page["runs"][session]
            self.assertEqual(run["initial_state_sha256"], saved["initial_state_sha256"])
            self.assertEqual(run["initial_state_sha256"], initial)
            matrix = json.loads((ROOT / "experiments/matched-host-v1.json").read_bytes())
            self.assertEqual(run["envelope_n"], saved["weight_n"] * matrix["right_normal_envelope_fraction"]["restricted"])
            self.assertEqual(run["weight_n"], saved["weight_n"])
            self.assertEqual(self.generated["model"]["weight_n"], saved["weight_n"])
            self.assertEqual((run["completed"], run["step_count"], run["termination"]),
                             (saved["completed"], saved["steps"], saved["termination"]))
            for side in ("left", "right"):
                for kind in ("normal", "resultant"):
                    metric = f"{side}_peak_{kind}_n"
                    self.assertEqual(run["metrics"][metric], saved[metric])
            self.assertEqual(run["metrics"]["rms_support_x_n"], saved["rms_support_x_n"])
            if saved["arm"] == "X2":
                label = "Unfaulted X2" if session.startswith("two-q-") else session[6:-2] + " / 1"
                self.assertEqual([f"{run['metrics'][s+'_peak_resultant_n']:.5f}" for s in ("left", "right")],
                                 self.printed[label])
            for sample, record in zip(run["cycles"], self.frames[session], strict=True):
                before = self.physics[session][record["first_step"]-1]
                self.assertEqual(sample["seq"], record["seq"])
                self.assertEqual(sample["time_s"], float(before["transfer_time_s"]))
                self.assertEqual(sample["support_x_n"], float(before["support_x_n"]))
                for index, side in enumerate(("left", "right")):
                    self.assertEqual(sample[side+"_normal_n"], record["observation"][side]["normal_force_n"])
                    self.assertEqual(sample[side+"_angle_rad"], record["observation"][side]["position_rad"])
                    self.assertEqual(sample[side+"_normal_n"], float(before[side+"_fz_n"]))
                    self.assertEqual(sample[side+"_command"], record["applied"][index])
                    self.assertEqual(sample[side+"_status"], record["decision"]["joints"][side+"_ankle"]["status"])
        for preset in page["presets"]:
            self.assertTrue(preset["matched"])
            baseline, candidate = self.metrics[preset["baseline"]], self.metrics[preset["comparison"]]
            if preset["id"] == "tradeoff":
                self.assertEqual((baseline["arm"], candidate["arm"]), ("L2", "X2"))
                self.assertIsNone(preset["fault_cycle"])
            else:
                self.assertEqual(baseline["arm"], "X2")
                self.assertEqual(candidate["session_id"], f"two-f-{preset['id']}-1")
                events = [f["seq"] for f in self.frames[candidate["session_id"]] if
                          any(j["status"] == "DEGRADED_APPROVED" for j in f["decision"]["joints"].values())]
                self.assertEqual(preset["fault_cycle"], min(events))
            both = page["runs"][preset["baseline"]]["sources"] + page["runs"][preset["comparison"]]["sources"]
            self.assertEqual(set(preset["sources"]), set(both))
        for path, source in page["sources"].items():
            raw = (ROOT / path).read_bytes()
            if path.endswith(".md"):
                raw = raw.replace(b"\r\n", b"\n")
            self.assertEqual(source["sha256"], hashlib.sha256(raw).hexdigest())
            self.assertTrue(source["url"].endswith("/" + path))

    def test_t30_generated_replay_and_scoring_windows(self):
        self.check_fidelity(self.generated)
        window = json.loads((ROOT / "experiments/authority-v1.json").read_bytes())["window_steps_inclusive"]
        self.assertEqual(self.generated["window_steps"], window)
        # Hash the actual NumPy v1 little-endian float payload, excluding its .npy header.
        with (STAGE / "matched/states/right-to-left-2-1.npy").open("rb") as state:
            self.assertEqual(state.read(8), b"\x93NUMPY\x01\x00")
            header = ast.literal_eval(state.read(struct.unpack("<H", state.read(2))[0]).decode("ascii").strip())
            self.assertEqual(header["descr"], "<f8")
            payload = state.read()
            self.assertEqual(len(payload), 8 * header["shape"][0])
        initial = hashlib.sha256(payload).hexdigest()
        for run in self.generated["runs"].values():
            self.assertEqual(run["initial_state_sha256"], initial)
            self.assertEqual(run["observed_window_steps"], window)

    def test_t31_committed_page_against_native_frames(self):
        parser = EmbeddedReplay()
        parser.feed((ROOT / "site/index.html").read_text(encoding="utf-8"))
        self.assertEqual(len(parser.blocks), 1)
        self.check_fidelity(parser.blocks[0])
        self.assertEqual(parser.blocks[0], self.generated)

    def test_real_terminal_stop_has_no_command_or_unobserved_peak(self):
        session = "two-f-default-off-1"
        metrics = json.loads((STAGE / "faults" / (session+".json")).read_bytes())["metrics"]
        frames = list(recorded_frames(STAGE / "faults" / (session+".jsonl.gz")))
        # The no-fallback run and X2 share the initial state and every applied command up to STOP.
        baseline = self.generated["presets"][0]["baseline"]
        self.assertEqual(metrics["initial_state_sha256"], self.metrics[baseline]["initial_state_sha256"])
        self.assertEqual([r["applied"] for r in frames[:-1]],
                         [r["applied"] for r in self.frames[baseline][:len(frames)-1]])
        rows = [{"step": step, **{k: float(r[k]) for k in replay_data.PHYSICS_FIELDS}}
                for step, r in self.physics[baseline].items() if step <= metrics["steps"]]
        run = replay_data.extract_run(metrics, frames, rows, "Stopped", [], self.generated["window_steps"], 0.8, False)
        self.assertFalse(run["completed"])
        self.assertEqual(run["observed_window_steps"], [self.generated["window_steps"][0], metrics["steps"]])
        last = run["cycles"][-1]
        for side in ("left", "right"):
            self.assertEqual(last[side+"_status"], "STOP")
            self.assertIsNone(last[side+"_command"])
        self.assertEqual(last["time_s"], float(rows[-1]["transfer_time_s"]))

    def test_unequal_initial_states_are_not_matched(self):
        a = {"initial_state_sha256": "one", "cycles": [], "sources": []}
        b = {**a, "initial_state_sha256": "two"}
        pair = replay_data.comparison({"a": a, "b": b}, "test", "Compare", "a", "b")
        self.assertFalse(pair["matched"])
