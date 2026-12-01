#!/bin/sh
# Run inside the selected Ubuntu distribution. Print no license values or user paths.
set -eu
. /etc/os-release
echo "distribution=$PRETTY_NAME"
uname -rm
awk '/^MemTotal:/ {print}' /proc/meminfo
df -B1 --output=size,avail,target /
for tool in qcc q++ mkqnximage qnxsoftwarecenter qemu-system-x86_64 gcc cmake python3 git; do
    if command -v "$tool" >/dev/null; then
        echo "$tool: present"
    else
        echo "$tool: missing from PATH"
    fi
done
for directory in /opt /usr/local /usr "$HOME"; do
    # Publish only counts. An arbitrarily placed private installation may escape discovery.
    count=$(find "$directory" -mindepth 1 -maxdepth 1 -iname '*qnx*' ! -iname '.qnx' | wc -l)
    case "$directory" in
        "$HOME") label='home' ;;
        *) label="$directory" ;;
    esac
    echo "QNX-named install candidates under $label: $count"
done
if [ -n "${QNX_HOST:-}" ]; then echo 'QNX_HOST configured: yes'; else echo 'QNX_HOST configured: no'; fi
if [ -n "${QNX_TARGET:-}" ]; then echo 'QNX_TARGET configured: yes'; else echo 'QNX_TARGET configured: no'; fi
if [ -c /dev/kvm ]; then
    ls -l /dev/kvm | awk '{print "KVM mode=" $1 " group=" $4}'
    python3 -c 'import os, fcntl; fd=os.open("/dev/kvm",os.O_RDWR); print("KVM_GET_API_VERSION=",fcntl.ioctl(fd,0xae00,0)); os.close(fd)' || echo "KVM API probe exited $?"
else
    echo '/dev/kvm: absent'
fi
COLUMNS=80 LINES=24 ps -eo comm= | awk '/^qemu-system/ {n++} END {print "running QEMU system processes:", n+0}'
