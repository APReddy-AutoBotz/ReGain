"""Run the G5 publication inventory, also scanning the two interrupted P1 stream prefixes."""
import gzip
import hashlib
import json
from pathlib import Path
import runpy
from unittest.mock import patch
import zlib


def main():
    source = Path("evidence/p1/20261201-phase/matched-01")
    inventory = json.loads((source / "partial-inventory.json").read_bytes())
    names = ("physics.csv.gz", "requests.jsonl.gz")
    partial = {inventory["raw_sha256"][name]: name for name in names}
    seen = {}
    decompress = gzip.decompress

    def scan_recording(data):
        try:
            return decompress(data)
        except EOFError:
            digest = hashlib.sha256(data).hexdigest()
            if digest not in partial:
                raise
            stream = zlib.decompressobj(16 + zlib.MAX_WBITS)
            prefix = stream.decompress(data) + stream.flush()
            if stream.eof or stream.unused_data or not prefix:
                raise ValueError("Expected one interrupted, nonempty gzip member")
            seen[partial[digest]] = {"compressed_sha256": digest, "readable_bytes_scanned": len(prefix),
                                     "readable_sha256": hashlib.sha256(prefix).hexdigest()}
            return prefix

    # The historical checker scans each returned byte string, including nested archives.
    # The original on-disk recordings and the incomplete T22 verdict are preserved.
    try:
        with patch.object(gzip, "decompress", scan_recording):
            runpy.run_path("evidence/g5/20261129-release/review-candidate.py", run_name="__main__")
    finally:
        Path("runs/g5/p1-partial-archives.json").write_text(json.dumps(seen, indent=2) + "\n", encoding="utf-8")
    if set(seen) != set(names):
        raise ValueError("The public inventory did not inspect both interrupted recordings")


if __name__ == "__main__":
    main()
