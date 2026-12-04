"""Verify two independently rendered VP9 streams, their posters and the offline replay."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import subprocess


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inspect(directory):
    metadata = json.loads((directory / "manifest.json").read_bytes())
    video = directory / "left-controller.webm"
    poster = (directory / "cycle-41.png").read_bytes()
    clip = video.read_bytes()
    assert sha(clip) == metadata["sha256"][video.name] and len(clip) < 3_000_000
    assert sha(poster) == metadata["sha256"]["cycle-41.png"]
    assert metadata["session"] == "two-f-kill-left-1" and metadata["preset"] == "kill-left"
    assert metadata["fault_cycle"] == 41 and metadata["camera"] == "Three-quarter"
    probe = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,r_frame_rate,pix_fmt",
        "-of", "json", str(video)]))["streams"]
    assert probe == [dict(codec_name="vp9", width=1280, height=720, r_frame_rate="25/1", pix_fmt="yuv420p")]
    output = subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-i", str(video), "-map", "0:v:0", "-pix_fmt", "yuv420p",
        "-hash", "sha256", "-f", "framehash", "-"], text=True)
    decoded = [line.rsplit(",", 1)[-1].strip() for line in output.splitlines() if line and line[0] != "#"]
    assert decoded == metadata["decoded_frame_sha256"]
    assert len(decoded) == len(metadata["observed_cycles"]) and len(set(decoded)) > 1
    cycles = metadata["observed_cycles"]
    assert cycles[0] == 1 and 41 in cycles and cycles[-1] == 260
    return metadata, clip, poster, decoded


def verify(first, second, page):
    a, clip, poster, frames = inspect(first)
    b, _, other_poster, other_frames = inspect(second)
    assert frames == other_frames and a["observed_cycles"] == b["observed_cycles"]
    assert poster == other_poster
    assert a["capture_source_sha256"] == b["capture_source_sha256"]
    document = page.read_bytes()
    for media, mime in ((clip, b"video/webm"), (poster, b"image/png")):
        assert document.count(b"data:" + mime + b";base64," + base64.b64encode(media)) == 1
    assert len(document) + len(clip) < 6_000_000
    return {
        "result": "PASS", "run": a["session"], "camera": a["camera"], "codec": a["codec"],
        "width": a["width"], "height": a["height"], "frames_per_second": a["fps"],
        "frames": len(frames), "duration_seconds": len(frames) / a["fps"],
        "first_and_last_cycle": [a["observed_cycles"][0], a["observed_cycles"][-1]],
        "poster_cycle": 41, "poster_frame_index": a["observed_cycles"].index(41),
        "decoded_frame_hashes_identical": True, "poster_hashes_identical": True,
        "decoded_hashes_list_sha256": sha(("\n".join(frames) + "\n").encode("ascii")),
        "first_media_sha256": a["sha256"], "second_media_sha256": b["sha256"],
        "first_capture_source_sha256": a["capture_source_sha256"],
        "second_capture_source_sha256": b["capture_source_sha256"],
        "clip_bytes": len(clip), "poster_bytes": len(poster),
        "self_contained_page_including_clip_and_poster_bytes": len(document),
        "self_contained_page_sha256": sha(document),
        "page_plus_separate_source_clip_bytes": len(document) + len(clip),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("page", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    receipt = json.dumps(verify(args.first, args.second, args.page), indent=2) + "\n"
    print(receipt, end="")
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(receipt.encode("utf-8"))
