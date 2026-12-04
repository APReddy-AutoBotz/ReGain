"""Read the visible sagittal positions in the verified left-controller-stop replay."""
import gzip
import hashlib
import itertools
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
POSES = ROOT / "evidence/final/20261204-poses/poses.json.gz"
SESSION = "two-f-kill-left-1"


def displacement(track):
    first, last = track[0], track[-1]
    def vector(a, b):
        return {"dx_m": b[1]-a[1], "dz_m": b[2]-a[2], "distance_m": math.dist(a[1:], b[1:]),
                "from_cycle": a[0], "to_cycle": b[0]}

    farthest = max(track, key=lambda p: math.dist(first[1:], p[1:]))
    widest = max(itertools.combinations(track, 2), key=lambda ab: math.dist(ab[0][1:], ab[1][1:]))
    return {
        "maximum_distance_from_first": vector(first, farthest), "maximum_pairwise_excursion": vector(*widest),
        "forward_axis_range_m": max(p[1] for p in track)-min(p[1] for p in track),
        "vertical_axis_range_m": max(p[2] for p in track)-min(p[2] for p in track),
        "net_first_to_last": vector(first, last),
    }


raw = POSES.read_bytes()
frames = json.loads(gzip.decompress(raw))["runs"][SESSION]
tracks = {"torso_center": [], "left_hip": [], "right_hip": []}
for frame in frames:
    parts = {part["name"]: part for part in frame["pose"]}
    t = parts["torso"]
    tracks["torso_center"].append((frame["seq"], (t["x1"]+t["x2"])/2, (t["z1"]+t["z2"])/2))
    for side in ("left", "right"):
        thigh = parts[side+"_thigh"]
        tracks[side+"_hip"].append((frame["seq"], thigh["x2"], thigh["z2"]))
print(json.dumps({
    "session": SESSION, "sample_count": len(frames), "source": POSES.relative_to(ROOT).as_posix(),
    "sha256": hashlib.sha256(raw).hexdigest(),
    "definition": "Pre-command cycle observations in world X (forward) and Z (up). Torso center is the midpoint of the torso capsule axis. Each hip hinge is the proximal endpoint of its thigh capsule. All distances are planar Euclidean distances, excluding illustrative lateral offsets.",
    "points": {name: displacement(rows) for name, rows in tracks.items()},
}, indent=2))
