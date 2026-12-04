"""Build the offline recorded replay from the repository's versioned evidence."""
import argparse
import base64
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from studio.replay_data import build_replay


def digest(text):
    raw = hashlib.sha256(text.encode("utf-8")).digest()
    return base64.b64encode(raw).decode("ascii")


THREE_PACKAGE = "https://registry.npmjs.org/three/-/three-0.160.1.tgz"
THREE_INTEGRITY = "Bgl2wPJypDOZ1stAxwfWAcJ0WQf7QzlptsxkjYiURPz+n5k4RBDLsq+6f9Y75TYxn6aHLcWz+JNmwTOXWrQTBQ=="


def three_engine(archive_path):
    if archive_path:
        package = archive_path.read_bytes()
    else:
        with urlopen(THREE_PACKAGE, timeout=60) as stream:
            package = stream.read()
    if hashlib.sha512(package).digest() != base64.b64decode(THREE_INTEGRITY):
        raise ValueError("Three.js package integrity check failed")
    vendor = ROOT / "studio/static/vendor"
    vendor.mkdir(exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(package), mode="r:gz") as archive:
        for member, dest in [("build/three.module.js", "three.module.js"), ("LICENSE", "three-LICENSE.txt")]:
            raw = archive.extractfile("package/" + member).read()
            (vendor / dest).write_bytes(raw)
    return (vendor / "three.module.js").read_text(encoding="utf-8")


def inline_module(engine, lab, replay):
    """Link the pinned standalone ES module into one hash-authorized file:// script."""
    # The upstream module has one final named export list. Resolve its public names
    # to local bindings, including aliases, without changing any upstream code.
    exports = re.search(r"^export \{ ([^}]+) \};\s*\Z", engine, re.M)
    if not exports:
        raise ValueError("Unexpected Three.js module export format")
    bindings = {}
    for specifier in exports[1].split(", "):
        local, _, public = specifier.partition(" as ")
        bindings[public or local] = local
    namespace = ",".join(f"{public}:{local}" for public, local in bindings.items())
    source_import = 'import * as THREE from "./vendor/three.module.js";'
    if lab.count(source_import) != 1 or lab.count("export const ReGainLab =") != 1:
        raise ValueError("Unexpected shared lab module interface")
    shared = lab.replace(source_import, f"const THREE=Object.freeze({{{namespace}}});")
    shared = shared.replace("export const ReGainLab =", "const ReGainLab =")
    return engine + "\n{\n" + shared + "\n" + replay + "\n}\n"


def build(output, archive_path=None, *, media_dir=None, render_fallback=False, capture_source=False):
    assets = ROOT / "studio" / "replay"
    shared = ROOT / "studio/static"
    css = "\n".join(path.read_text(encoding="utf-8") for path in (assets / "replay.css", shared / "lab.css"))
    # Keep the recorded page self-contained, including the engine licence.
    engine = three_engine(archive_path)
    licence = (shared / "vendor/three-LICENSE.txt").read_text(encoding="utf-8")
    js = f"/* {licence} */\n" + inline_module(
        engine, (shared / "lab.js").read_text(encoding="utf-8"), (assets / "replay.js").read_text(encoding="utf-8"))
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
    seed = page.replace("{{CLIP_VIDEO}}", "").replace("{{CLIP_POSTER}}", "").encode("utf-8")
    if capture_source:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(seed)
        return
    media_dir = media_dir or assets / "media"
    if render_fallback:
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "capture.html"
            source.write_bytes(seed)
            subprocess.run(["node", str(ROOT / "scripts/render-fallback.cjs"), str(source), str(media_dir)], check=True)
    manifest = json.loads((media_dir / "manifest.json").read_bytes())
    if manifest["capture_source_sha256"] != hashlib.sha256(seed).hexdigest():
        raise ValueError("Fallback media predates this replay source. Rebuild with --render-fallback.")
    video_bytes = 0
    for token, filename, mime in (("{{CLIP_VIDEO}}", "left-controller.webm", "video/webm"),
                                  ("{{CLIP_POSTER}}", "cycle-41.png", "image/png")):
        raw = (media_dir / filename).read_bytes()
        if hashlib.sha256(raw).hexdigest() != manifest["sha256"][filename]:
            raise ValueError(f"{filename}: fallback media checksum differs")
        if mime == "video/webm":
            video_bytes = len(raw)
            if video_bytes >= 3_000_000:
                raise ValueError("The recorded fallback must be under 3 MB")
        if page.count(token) != 1:
            raise ValueError(f"Expected one media placeholder {token}")
        page = page.replace(token, f"data:{mime};base64," + base64.b64encode(raw).decode("ascii"))
    page_bytes = page.encode("utf-8")
    if len(page_bytes) + video_bytes >= 6_000_000:
        raise ValueError("The offline page plus a separate source copy of the clip must be under 6 MB")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(page_bytes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "site/index.html")
    parser.add_argument("--three-archive", type=Path, help="Cached copy of the pinned npm tarball")
    parser.add_argument("--media-dir", type=Path, help="Directory containing the generated fallback assets")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--render-fallback", action="store_true", help="Render and encode fresh media before packaging")
    mode.add_argument("--capture-source", action="store_true", help="Build an intermediate replay for headless capture")
    args = parser.parse_args()
    build(args.output, args.three_archive, media_dir=args.media_dir, render_fallback=args.render_fallback,
          capture_source=args.capture_source)
