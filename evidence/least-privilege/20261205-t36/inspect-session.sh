#!/bin/sh
# Run as the regular project user in a new empty directory with input.bin.
# Keep stdin open through READY to inspect the same processes that make decisions.
set -eu
openssl dgst -sha256 "$1" > executable.sha256
mkfifo input.fifo
"$@" <input.fifo >frames.bin 2>controller.stderr &
parent=$!
exec 3>input.fifo
n=0
while [ ! -s frames.bin ] && [ "$n" -lt 5 ]; do sleep 1; n=$((n+1)); done
test -s frames.bin
pidin -F '%a %e %p %U %W %Y' | awk -v parent="$parent" '$1==parent || $2==parent' >processes
while read -r pid ppid priority ruid euid suid; do
    printf 'pid=%s ppid=%s priority=%s ruid=%s euid=%s suid=%s\n' \
        "$pid" "$ppid" "$priority" "$ruid" "$euid" "$suid"
    pidin -p "$pid" -F '%k'
done <processes >abilities
cat input.bin >&3
exec 3>&-
rc=0
wait "$parent" || rc=$?
echo "$rc" >exit-status
exit "$rc"
