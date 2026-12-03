"""Create the supplemental host and QNX preview freezes after the Stage C readback."""
import argparse
import hashlib
import json
from pathlib import Path


def file_hash(path, text=False):
    content=Path(path).read_bytes()
    return hashlib.sha256(content.replace(b"\r\n",b"\n") if text else content).hexdigest()


def publish(name, body):
    with Path("experiments",name).open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(body,stream,indent=2,sort_keys=True)
        stream.write("\n")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("target",choices=("host","native"))
    a=p.parse_args()
    base="evidence/v2/20261201-stage-c/matched"
    if a.target=="host":
        audit=json.loads(Path(base,"reintegration.json").read_bytes())
        if audit["status"]!="PASS" or audit["final_states"]!=80:
            raise ValueError("complete the host-only matrix and replay first")
        inputs=["experiments/v2-runtime-v1.json","experiments/v2-matched-protocol.md","experiments/two_matched.py",
                "experiments/two_readback.py","experiments/authority_v2.py","controller/supervision/two_portable.py"]
        evidence=[Path(base,n) for n in ("results.json","reintegration.json","manifest.json","substeps.csv.gz","cycles.jsonl.gz")]
        evidence.extend(sorted(Path(base,"states").glob("*.npy")))
        publish("two-host-v1.json",{"input_sha256":{n:file_hash(n,True) for n in inputs},
                "artifact_sha256":{n.as_posix():file_hash(n) for n in evidence},"mode":"HOST-ONLY"})
    else:
        inputs=["experiments/two-host-v1.json","controller/qnx/two_loop.cpp","controller/qnx/two_service.cpp",
                "controller/qnx/two_service.h","controller/qnx/regain_pair_diag.cpp","scripts/build-two-qnx.sh",
                "protocol/two_guest.py","experiments/two_faults.py"]
        publish("two-native-v1.json",{"baseline":"experiments/v2-runtime-v1.json",
                "input_sha256":{n:file_hash(n,True) for n in inputs},
                "guest_elf_sha256":{n:file_hash(Path("build/qnx",n)) for n in ("regain-two-loop","regain-two-diag")}})


if __name__=="__main__":
    main()
