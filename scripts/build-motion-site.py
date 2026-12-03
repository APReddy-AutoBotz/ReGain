"""Assemble the public Pages artifact with local WASM assets and the offline replay."""
import argparse
import ast
import base64
import hashlib
import io
import json
from pathlib import Path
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
PACKAGE = "https://registry.npmjs.org/@mujoco/mujoco/-/mujoco-3.6.1.tgz"
INTEGRITY = "K6w6WaV/poQqMNUNqTNvof5/4BASkO6/S9+b7xj4g4FF322v3DeAraKxvCVLqma66G6EiEY4qdFp03r3TZj3ow=="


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


def build(args):
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "site/index.html", out / "compare.html")
    for name in ("index.html", "motion.css", "motion.js", "solver.js", "worker.js"):
        shutil.copyfile(APP / name, out / name)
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
