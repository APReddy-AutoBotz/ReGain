"""Extract the vendor's unchanged QEMU boot disk to a sparse file on Windows."""
import argparse
import gzip
import hashlib
import io
import os
from pathlib import Path
import shutil
import subprocess
import tarfile


class Shards(io.RawIOBase):
    def __init__(self, paths):
        self.paths = iter(paths)
        self.current = None

    def readable(self):
        return True

    def readinto(self, buffer):
        while True:
            if self.current is None:
                path = next(self.paths, None)
                if path is None:
                    return 0
                self.current = path.open("rb")
            n = self.current.readinto(buffer)
            if n:
                return n
            self.current.close()
            self.current = None

    def close(self):
        if self.current is not None:
            self.current.close()
        super().close()


def extract(parts, dest):
    if os.name != "nt":
        raise ValueError("This extractor uses the Windows sparse-file attribute.")
    paths = sorted((p for p in parts.glob("qnx_sdp8.0_qemu_quickstart_*.tar.gz.*")
                    if p.suffix[1:].isdecimal()), key=lambda p: int(p.suffix[1:]))
    if not paths or [p.suffix for p in paths] != [f".{i}" for i in range(len(paths))]:
        raise ValueError("Expected a single release with contiguous numbered shards.")
    if len({p.with_suffix("").name for p in paths}) != 1:
        raise ValueError("Selected directory contains multiple QSTI releases.")
    dest.mkdir(parents=True, exist_ok=False)
    partial = dest / "disk-qemu.partial"
    digest = hashlib.sha256()
    count = written = 0
    zero = bytes(1024 * 1024)
    with Shards(paths) as raw, io.BufferedReader(raw, len(zero)) as buf, gzip.GzipFile(fileobj=buf) as gz:
        with tarfile.open(mode="r|", fileobj=gz, bufsize=len(zero)) as archive:
            for member in archive:
                if member.name.removeprefix("./") != "qemu/output/disk-qemu":
                    continue
                if not member.isfile() or member.size <= 0 or count:
                    raise ValueError("Invalid or duplicate vendor disk member.")
                partial.touch(exist_ok=False)
                subprocess.run(["fsutil", "sparse", "setflag", str(partial.resolve())], check=True)
                if not partial.stat().st_file_attributes & 512:
                    raise RuntimeError("The filesystem did not mark the new disk sparse.")
                with partial.open("r+b") as out, archive.extractfile(member) as source:
                    while chunk := source.read(len(zero)):
                        digest.update(chunk)
                        if chunk == zero or (len(chunk) < len(zero) and not any(chunk)):
                            out.seek(len(chunk), os.SEEK_CUR)
                        else:
                            if shutil.disk_usage(dest).free < 2**30 + len(chunk):
                                raise OSError("Insufficient storage for the remaining nonzero disk regions.")
                            out.write(chunk)
                            written += len(chunk)
                        count += len(chunk)
                    if count != member.size:
                        raise ValueError("Truncated vendor disk member.")
                    out.truncate(count)
        # tar terminates before the enclosing gzip footer. Validate its CRC and length.
        while gz.read(len(zero)):
            pass
    if not count:
        raise ValueError("Vendor disk member missing.")
    partial.rename(dest / "disk-qemu")
    print(f"disk_bytes={count} data_bytes_written={written} sha256={digest.hexdigest()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parts", type=Path, help="installed QNX image directory")
    parser.add_argument("dest", type=Path, help="fresh private runtime directory on a sparse-capable volume")
    args = parser.parse_args()
    extract(args.parts, args.dest)
