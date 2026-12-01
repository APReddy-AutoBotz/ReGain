"""Pin locally rebuilt P1 ELF files and the sources that can differ from G3."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = (
    "controller/qnx/native_loop.cpp", "controller/qnx/supervisor_service.cpp",
    "controller/qnx/supervisor_service.h", "controller/qnx/paced_instrumentation.cpp", "controller/qnx/tcp_ingress.cpp",
    "controller/qnx/diag_snapshot.h", "controller/qnx/diag_snapshot.cpp", "controller/qnx/regain_diag.cpp",
    "controller/supervision/guard.cpp", "controller/supervision/guard.h",
    "experiments/g3_transport.py", "experiments/matched_native.py", "experiments/release_equivalence.py",
    "protocol/qnx_ssh_session.py", "protocol/native_loop.py", "protocol/host_gate.py",
    "scripts/build-qnx.sh", "scripts/build-qnx-paced.sh",
)


def main():
    builds = {}
    for name in ("regain-loop", "regain-loop-paced", "regain-diag"):
        data = (ROOT / "build/qnx" / name).read_bytes()
        if not data.startswith(b"\x7fELF\x02\x01"):
            raise ValueError(f"expected a rebuilt 64-bit ELF: {name}")
        builds[name] = hashlib.sha256(data).hexdigest()
    pins = {p: hashlib.sha256((ROOT / p).read_bytes().replace(b"\r\n", b"\n")).hexdigest() for p in SOURCES}
    result = {"baseline": "experiments/g3-runtime-v1.json", "guest_elf_sha256": builds, "input_sha256": pins}
    (ROOT / "experiments/p1-runtime-v1.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
