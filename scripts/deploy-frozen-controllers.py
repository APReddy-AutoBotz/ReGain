"""Provision hash-pinned ReGain binaries via the existing local guest sign-in.

Run under Ubuntu from the repository root after the QNX build. The default
freeze is G3. Select P1 to provision its controllers and optional diagnostic
manager alongside G3 under distinct digest names.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shlex
import stat
import subprocess


# The target directory and filename contract belong to the frozen transport.
# mkdir serializes publication for a specific basename. Its trap removes only
# the files this upload created. An existing matching file is verified in place.
PUBLISH = """
set -eu
umask 077
test "$(uname -s)" = QNX
test "$(uname -r)" = 8.0.0
dir=/tmp/regain-20261128
test ! -L "$dir"
test -d "$dir" || mkdir "$dir" || test -d "$dir"
cd "$dir"
owner=$(id -u)
perms=$(LC_ALL=C ls -ldn .)
set -- $perms
test "$3" = "$owner"
case "$1" in ?????w*|????????w*) exit 2;; esac
lock=.$name.publish
mkdir "$lock"
trap 'rm -f "$lock/payload"; rmdir "$lock"' EXIT
# Consume stdin on every invocation so the caller can detect a short send.
cat > "$lock/payload"
digest() { result=$(openssl dgst -sha256 "$1") && printf '%s' "${result##* }"; }
test "$(digest "$lock/payload")" = "$expected"
test ! -L "$name"
if test -e "$name"; then
    test -f "$name" && test -x "$name" && test "$(digest "$name")" = "$expected" || exit 3
    action=verified
else
    chmod 700 "$lock/payload"
    mv "$lock/payload" "$name"
    action=installed
fi
test "$(digest "$name")" = "$expected"
printf '%s %s %s\\n' "$action" "$name" "$expected"
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paced", action="store_true", help="Also provision the instrumented timing controller.")
    series = parser.add_mutually_exclusive_group()
    series.add_argument("--two", action="store_true", help="Provision the separate two-commanded-ankle executable.")
    series.add_argument("--v2", action="store_true", help="Select the preview runtime.")
    series.add_argument("--p1-1", action="store_true", help="Select the P1.1 follow-up freeze.")
    series.add_argument("--p1", action="store_true", help="Select the separately frozen P1 executables.")
    parser.add_argument("--diag", action="store_true", help="Also provision the read-only P1 diagnostic manager.")
    args = parser.parse_args()
    if args.diag and not (args.p1 or args.p1_1 or args.v2 or args.two):
        parser.error("--diag requires --p1")
    runtime = Path.home() / ".local/state/regain/qsti-20261128-a"
    master = runtime / "session-ssh.sock"
    for path, kind in ((runtime, stat.S_ISDIR), (master, stat.S_ISSOCK)):
        info = path.lstat()
        if not kind(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("Expected the private, authenticated ReGain runtime and session socket")
    freeze = "p1-runtime-v1.json" if args.p1 else "g3-runtime-v1.json"
    if args.p1_1:
        freeze = "p1-1-runtime-v1.json"
    if args.v2:
        freeze = "v2-runtime-v1.json"
    if args.two:
        if args.paced:
            parser.error("The two-ankle preview supports lockstep execution")
        freeze = "two-native-v1.json"
    pins = json.loads((Path("experiments") / freeze).read_bytes())["guest_elf_sha256"]
    programs = ["regain-loop", "regain-loop-paced"] if args.paced else ["regain-loop"]
    if args.two:
        programs = ["regain-two-loop"]
    if args.diag:
        programs.append("regain-two-diag" if args.two else "regain-diag")
    for program in programs:
        payload = (Path("build/qnx") / program).read_bytes()
        digest = hashlib.sha256(payload).hexdigest()
        if digest != pins[program] or not payload.startswith(b"\x7fELF\x02\x01"):
            raise ValueError("Rebuild did not match the frozen QNX executable: " + program)
        name = program + "-" + digest[:16]
        remote = "name=" + shlex.quote(name) + "\nexpected=" + digest + "\n" + PUBLISH
        subprocess.run(["ssh", "-F", "/dev/null", "-T", "-S", str(master), "-o", "ControlMaster=no",
                        "-o", "BatchMode=yes", "-o", "ProxyCommand=/bin/false", "-o", "ClearAllForwardings=yes",
                        "-p", "45222", "qnxuser@127.0.0.1", remote],
                       input=payload, timeout=30, check=True)


if __name__ == "__main__":
    main()
