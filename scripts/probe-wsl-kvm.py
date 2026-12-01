"""Local WSL2 prerequisite probe. Creates and closes an empty VM, never a vCPU."""

import fcntl
import grp
import os
from pathlib import Path
import stat
import sys


def main():
    device = Path("/dev/kvm")
    print("context=" + ("root" if os.geteuid() == 0 else "normal user"))
    flags = set()
    for line in Path("/proc/cpuinfo").read_text().splitlines():
        if line.startswith("flags") and ":" in line:
            flags.update(line.partition(":")[2].split())
            break
    print("guest_visible_cpu_flags", {flag: flag in flags for flag in ("vmx", "svm", "hypervisor")})
    for location in ("/sys/module/kvm_intel/parameters/nested", "/sys/module/kvm_amd/parameters/nested"):
        path = Path(location)
        if path.is_file():
            print("module_nested_setting", path.parent.parent.name, path.read_text().strip())
    print("WSLg_display_configured", bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")))
    try:
        info = device.stat()
        group = grp.getgrgid(info.st_gid)
        print("device_mode", stat.filemode(info.st_mode), "device_group", group.gr_name)
        print("effective_device_group", info.st_gid in {os.getegid(), *os.getgroups()})
        kvm = os.open(device, os.O_RDWR | os.O_CLOEXEC)
        try:
            print("KVM_GET_API_VERSION", fcntl.ioctl(kvm, 0xAE00, 0))
            vm = fcntl.ioctl(kvm, 0xAE01, 0)
            os.close(vm)
            print("KVM_CREATE_VM succeeded; empty VM closed")
        finally:
            os.close(kvm)
    except OSError as error:
        print("KVM probe failed", "errno", error.errno, error.strerror)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
