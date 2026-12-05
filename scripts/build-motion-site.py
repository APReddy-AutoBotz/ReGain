"""Assemble the public Pages artifact with local WASM assets and the offline replay."""
import argparse
import ast
import base64
import hashlib
from html import escape
import io
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tarfile
import tempfile
from urllib.request import urlopen
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "studio/motion"
MODEL = ROOT / "sim/third_party/dm_control"
MUJOCO_VERSION = "3.6.1"
PACKAGE = f"https://registry.npmjs.org/@mujoco/mujoco/-/mujoco-{MUJOCO_VERSION}.tgz"
INTEGRITY = "K6w6WaV/poQqMNUNqTNvof5/4BASkO6/S9+b7xj4g4FF322v3DeAraKxvCVLqma66G6EiEY4qdFp03r3TZj3ow=="
SOURCE = "https://github.com/APReddy-AutoBotz/ReGain/blob/c64fe1f6d9f238ba928fffc48aedf69e66e56b84"


def inputs():
    model = ET.parse(MODEL / "walker.xml").getroot()
    # The Pages build uses the single-threaded engine, including MJCF compilation.
    model.insert(0, ET.Element("compiler", {"usethread": "false"}))
    for include in list(model.findall("include")):
        index = list(model).index(include)
        model.remove(include)
        for item in reversed(list(ET.parse(MODEL / include.attrib["file"]).getroot())):
            model.insert(index, item)
    hashes = json.loads((ROOT / "experiments/two-host-v1.json").read_bytes())["artifact_sha256"]
    states = {}
    for direction in ("left-to-right", "right-to-left"):
        path = f"evidence/v2/20261201-stage-c/matched/states/{direction}-2-1.npy"
        raw = (ROOT / path).read_bytes()
        if hashlib.sha256(raw).hexdigest() != hashes[path] or raw[:8] != b"\x93NUMPY\x01\x00":
            raise ValueError(f"Unexpected conditioning file {path}")
        size, = struct.unpack_from("<H", raw, 8)
        header = ast.literal_eval(raw[10:10 + size].decode("ascii").strip())
        if header["descr"] != "<f8" or header["fortran_order"] or len(header["shape"]) != 1:
            raise ValueError("Expected a vector of little-endian doubles")
        states[direction] = struct.unpack(f"<{header['shape'][0]}d", raw[10 + size:])
    return {"xml": ET.tostring(model, encoding="unicode"), "states": states,
            "movement": json.loads((ROOT / "experiments/authority-v1.json").read_bytes())}


def public_pages(out):
    """Use the exact comparison embedded in the replay to typeset the headline."""
    shutil.copyfile(ROOT / "site/index.html", out / "compare.html")
    replay = (out / "compare.html").read_text(encoding="utf-8")
    payload = re.search(r'<script id="replay-data" type="application/json">(.*?)</script>', replay, re.S)
    records = json.loads(payload[1])
    preset, = [p for p in records["presets"] if p["id"] == "kill-left"]
    reference, killed = (records["runs"][preset[key]] for key in ("baseline", "comparison"))
    if not preset["matched"] or not all(r["completed"] for r in (reference, killed)):
        raise ValueError("The headline requires a complete matched comparison")
    before, after = (r["metrics"]["right_peak_resultant_n"] for r in (reference, killed))
    requirements = (ROOT / "sim/requirements-win-py312.txt").read_text(encoding="utf-8")
    native_version = re.search(r"^mujoco==([\d.]+)$", requirements, re.M)[1]
    target = (ROOT / "evidence/g0-a/20261129-native/target-probes.md").read_text(encoding="utf-8")
    qnx_version = re.search(r"`QNX (\d+\.\d+)\.\d+ x86pc`", target)[1]
    label = (f"Runs in your browser. Same portable policies and guards; not the QNX kernel; "
             f"MuJoCo {MUJOCO_VERSION} here, {native_version} in the native runs.")
    values = {
        "RESULT_TITLE": preset["label"], "REFERENCE_N": f"{before:.1f}", "KILLED_N": f"{after:.1f}",
        "CHANGE_N": f"{after - before:+.1f}", "CHANGE_PERCENT": f"{100 * (after - before) / reference['weight_n']:.1f}",
        "QNX_VERSION": qnx_version, "BROWSER_LABEL": label,
        "SOURCE": SOURCE, "TRACE": SOURCE + "/evidence/sprint/20261203-pair-console/trace-excerpt.txt",
    }
    landing = ROOT / "studio/landing"
    template = (landing / "index.html").read_text(encoding="utf-8")
    html = re.sub(r"\{\{([A-Z_]+)\}\}", lambda m: escape(values[m[1]]), template)
    (out / "index.html").write_text(html, encoding="utf-8")
    for name in ("landing.css", "landing.js", "above-knee-poster.png", "above-knee.webm"):
        shutil.copyfile(landing / name, out / name)
    motion = (APP / "index.html").read_text(encoding="utf-8").replace("{{BROWSER_LABEL}}", escape(label))
    for name in ("transfer.html", "exploratory.html"):
        (out / name).write_text(motion, encoding="utf-8")
    for name in ("motion.css", "motion.js", "solver.js", "worker.js", "view-walker.js"):
        shutil.copyfile(APP / name, out / name)
    shared = ROOT / "studio/static"
    for name in ("lab.css", "lab.js"):
        shutil.copyfile(shared / name, out / name)
    shutil.copytree(shared / "vendor", out / "vendor", dirs_exist_ok=True)


def build(args):
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    public_pages(out)
    shutil.copytree(APP / "licenses", out / "licenses", dirs_exist_ok=True)
    shutil.copyfile(MODEL / "LICENSE", out / "licenses/dm_control.txt")
    (out / "walker.json").write_text(json.dumps(inputs(), separators=(",", ":")), encoding="utf-8")
    if args.archive:
        package = args.archive.read_bytes()
    else:
        with urlopen(PACKAGE, timeout=60) as response:
            package = response.read()
    if hashlib.sha512(package).digest() != base64.b64decode(INTEGRITY):
        raise ValueError("MuJoCo WASM package integrity check failed")
    with tarfile.open(fileobj=io.BytesIO(package), mode="r:gz") as archive:
        for name in ("mujoco.js", "mujoco.wasm"):
            (out / name).write_bytes(archive.extractfile("package/" + name).read())
    sources = [ROOT / "controller/core/policy.cpp", ROOT / "controller/supervision/guard.cpp", APP / "controller.cpp"]
    with tempfile.TemporaryDirectory(dir=out) as temp:
        objects = []
        for source in sources:
            obj = Path(temp) / (source.stem + ".o")
            subprocess.run([args.compiler, "--target=wasm32-unknown-unknown", "-std=c++17", "-O2", "-mbulk-memory",
                            "-ffreestanding", "-fno-exceptions", "-fno-rtti", "-c", source, "-o", obj], check=True)
            objects.append(obj)
        subprocess.run([args.linker, "-flavor", "wasm", "--no-entry", "--strip-all", "--export=reset_pair",
                        "--export=observe", "--export=decide", "--export=command",
                        *objects, "-o", out / "controller.wasm"], check=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output", type=Path)
    ap.add_argument("--compiler", default="clang++")
    ap.add_argument("--linker", default="ld.lld")
    ap.add_argument("--archive", type=Path, help="Optional cached copy of the pinned npm tarball")
    build(ap.parse_args())
