"""Create the initial preview runtime from the exact P1.1 inputs and installed QNX rebuilds."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "experiments/p1-1-runtime-v1.json"
TARGET = BASE.with_name("v2-runtime-v1.json")
base = json.loads(BASE.read_bytes())
sources = set(base["input_sha256"]) | {
    "controller/core/policy.cpp", "controller/core/policy.h", "controller/core/policy.py",
    "experiments/transfer.py", "protocol/roles.py", "experiments/role_equivalence.py",
    "experiments/roles-v2-protocol.md", "experiments/p1-1-runtime-v1.json",
    "protocol/observation.py", "controller/qnx/observation_reader.cpp",
}
pins = {n:hashlib.sha256((ROOT/n).read_bytes().replace(b"\r\n",b"\n")).hexdigest() for n in sorted(sources)}
builds = {}
for name in base["guest_elf_sha256"]:
    data = (ROOT / "build/qnx" / name).read_bytes()
    if not data.startswith(b"\x7fELF\x02\x01"):
        raise ValueError(f"missing 64-bit QNX rebuild for {name}")
    builds[name] = hashlib.sha256(data).hexdigest()
result = {"baseline":"experiments/p1-1-runtime-v1.json", "guest_elf_sha256":builds, "input_sha256":pins}
if TARGET.exists():
    if json.loads(TARGET.read_bytes()) != result:
        raise SystemExit("Committed freeze differs from the build or sources")
else:
    with TARGET.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result,out,indent=2)
        out.write("\n")
