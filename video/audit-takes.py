"""Check each exported native run and each encoded frame before choosing one continuous cut."""
import argparse
import json
import re
import subprocess
from pathlib import Path
from zipfile import ZipFile

from build import FPS, VIDEO, digest


def audit(folder):
    receipt = json.loads((folder / "receipt.json").read_bytes())
    media = folder / "raw.mkv"
    export = folder / "export.zip"
    assert digest(media) == receipt["raw_sha256"] and digest(export) == receipt["export_sha256"]
    console = json.loads((folder / "console.json").read_bytes())
    assert console["exit"] == 0 and "QNX 8.0.0 x86pc" in console["stdout"]
    with ZipFile(export) as archive:
        assert archive.testzip() is None and "telemetry.csv" in archive.namelist()
        run = json.loads(archive.read("run.json"))
    assert run["id"] == receipt["session"] and run["status"] == "completed" and run["simulation_only"]
    assert run["manifest"]["transport"] == "stdio" and run["manifest"]["channel_exit"] == 0
    assert run["config"] == {"arm":"X2", "roles":"two-prosthesis", "direction":"right-to-left",
                             "offset":0, "degraded":True, "profile":"restricted", "policy_budget_ms":50}
    rows = run["samples"]
    assert [s["seq"] for s in rows] == list(range(1, 261)) and run["steps"] == 1040
    assert all(s["joints"]["right_ankle"]["status"] == "APPROVED" for s in rows)
    kill, = [e for e in run["events"] if e["kind"] == "policy_killed"]
    assert kill["joint"] == "left"
    ramp = [(s["seq"], s["joints"]["left_ankle"]["command"]) for s in rows
            if s["joints"]["left_ankle"]["reason"] == "DISCONNECTED" and
            s["joints"]["left_ankle"]["status"] == "DEGRADED_APPROVED"]
    assert ramp[0][0] >= kill["before_seq"] and ramp[-1][0] == 260
    assert len(ramp) == 261 - ramp[0][0] and ramp[-1][1] == 0
    assert all(abs(b[1]) <= abs(a[1])+1e-12 for a, b in zip(ramp, ramp[1:]))
    frame_data = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "frame=best_effort_timestamp_time", "-of", "json", media])
    pts = [float(f["best_effort_timestamp_time"]) for f in json.loads(frame_data)["frames"]]
    # One actual output picture at every scheduled 30 Hz timestamp, within Matroska's millisecond tick.
    assert all(abs(pts[i] - i/FPS) <= .0011 for i in range(len(pts)))
    assert len(pts) == int(receipt["ffprobe"]["streams"][0]["nb_read_frames"])
    counters = (folder / "raw-progress.txt").read_text()
    dropped = int(re.findall(r"^drop_frames=(\d+)", counters, re.M)[-1])
    assert "progress=end" in counters
    return {"session":run["id"], "file":media.relative_to(VIDEO).as_posix(), "sha256":digest(media),
            "export":export.relative_to(VIDEO).as_posix(), "export_sha256":digest(export),
            "frames":len(pts), "fps":FPS, "encoder_dropped":dropped,
            "dropped_fraction":dropped/(len(pts)+dropped), "left_killed_before_seq":kill["before_seq"],
            "first_degraded_seq":ramp[0][0], "first_zero_seq":next(seq for seq, value in ramp if value==0),
            "right_approved":len(rows)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("take")
    parser.add_argument("--in-frame", required=True, type=int)
    parser.add_argument("--frames", required=True, type=int)
    args = parser.parse_args()
    takes = VIDEO / "takes"
    passing = {}
    for file in sorted(takes.glob("take-*/receipt.json")):
        if json.loads(file.read_bytes())["status"] == "CAPTURED":
            passing[file.parent.name] = audit(file.parent)
    assert len(passing) >= 3 and len({r["session"] for r in passing.values()}) == len(passing)
    chosen = passing[args.take]
    end = args.in_frame + args.frames
    assert 0 <= args.in_frame < end <= chosen["frames"] and chosen["dropped_fraction"] < .01
    data = {**chosen, "take":args.take, "complete_takes":len(passing),
            "in":args.in_frame/FPS, "out":end/FPS, "playback_speed":1, "audited_runs":passing}
    (takes / "selected.json").write_text(json.dumps(data, indent=2)+"\n", encoding="utf-8")
    print(json.dumps({k: (v["frames"], v["first_degraded_seq"], v["first_zero_seq"]) for k,v in passing.items()}))


if __name__ == "__main__":
    main()
