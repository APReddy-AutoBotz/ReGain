#!/bin/sh
# Owner executes a digest-verified copy at the QNX root console.
set -eu
umask 077
test "$(id -u)" = 0
test ! -e /dev/regain/status || { echo 'A status manager is already registered'; exit 1; }
rootdir=/tmp/regain-root-sprint3
binary=/tmp/regain-20261128/regain-two-diag-2dfb839d3ca14416
test -f "$binary"
cp "$binary" "$rootdir/diag"
expected=2dfb839d3ca14416e1dba0de0ed88e149da3e4e46d63bcb64acca3bb7f27fabc
actual=$(openssl dgst -sha256 "$rootdir/diag")
test "${actual##* }" = "$expected"
chmod 700 "$rootdir/diag"
d=/tmp/regain-t14-sprint3pair
start=/tmp/regain-20261128/t14-start-sprint3pair
test ! -e "$start" && test ! -L "$start"
mkdir "$d"
chmod 711 "$d"
"$rootdir/diag" two-diag-v2 > "$rootdir/status.log" 2>&1 &
manager=$!
i=0
while ! test -c /dev/regain/status; do
    kill -0 "$manager" || { cat "$rootdir/status.log"; exit 1; }
    i=$((i+1))
    test "$i" -lt 30 || exit 1
    sleep 0.1
done
cat "$rootdir/status.log"
(
    i=0
    while ! test -f "$start"; do
        i=$((i+1))
        test "$i" -le 1800 || exit 1
        sleep 1
    done
    tracelogger -s 4 -S 12M -F2 -f "$d/capture.kev" > "$d/logger.log" 2>&1 &
    logger=$!
    while ! test -s "$d/capture.kev" && kill -0 "$logger" 2>/dev/null; do sleep 0.02; done
    : > "$d/running"
    rc=0
    wait "$logger" || rc=$?
    test ! -f "$d/capture.kev" || chown qnxuser "$d/capture.kev"
    echo "$rc" > "$d/exit"
    chmod 644 "$d/exit"
) &
: > "$d/armed"
echo 'PAIR READY'
