"""Build the offline recorded replay from the repository's versioned evidence."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from studio.replay_data import build_replay


def digest(text):
    raw = hashlib.sha256(text.encode("utf-8")).digest()
    return base64.b64encode(raw).decode("ascii")


def build(output):
    assets = ROOT / "studio" / "replay"
    css = (assets / "replay.css").read_text(encoding="utf-8")
    js = (assets / "replay.js").read_text(encoding="utf-8")
    data = json.dumps(build_replay(ROOT), separators=(",", ":"), sort_keys=True, allow_nan=False)
    pieces = {
        "{{CSS_HASH}}": digest(css), "{{JS_HASH}}": digest(js),
        "{{CSS}}": css, "{{JS}}": js, "{{REPLAY_DATA}}": data.replace("<", "\\u003c"),
    }
    page = (assets / "index.html").read_text(encoding="utf-8")
    for key, value in pieces.items():
        if page.count(key) != 1:
            raise ValueError(f"expected one placeholder {key}")
        page = page.replace(key, value)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(page.encode("utf-8"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "site/index.html")
    build(parser.parse_args().output)
