# Local development environment and setup runbook

This guide describes planned setup, not a verified installation. Use the official current instructions and record actual versions and errors. Target: x86_64 QNX 8.0 in QEMU; host simulation runs on Windows or supported Linux environment. No physical hardware required for the hackathon concept.

## Host inventory (PowerShell, read only)
```powershell
Get-ComputerInfo | Select-Object WindowsProductName, WindowsVersion, OsArchitecture, CsTotalPhysicalMemory
Get-CimInstance Win32_Processor | Select-Object Name, NumberOfCores, NumberOfLogicalProcessors, VirtualizationFirmwareEnabled
Get-PSDrive -PSProvider FileSystem
git --version
python --version
cmake --version
wsl --status
wsl --list --verbose
```
Missing tools may return errors; record them. Do not change firmware, Hyper-V, WSL, disk partitions or install packages without owner consent. Plan for a lightweight VM and headless physics. 16 GB RAM may be tight with nested virtualization. Record actual capacity, no promises.

## QNX official path
1. Owner registers and accepts noncommercial license at https://www.qnx.com/getqnx. Download QNX Software Center and install SDP 8.0. Keep license credentials outside git. See https://www.qnx.com/developers/docs/qnxeverywhere/com.qnx.doc.target_images/topic/qsti_qemu/about.html .
2. Official QSTI for QEMU is supported on Ubuntu 22.04 or 24.04. Windows SDP host support does not mean this specific QSTI works natively on Windows. Prefer supported Ubuntu environment with working virtualization; WSL2/nested QEMU acceleration/network support is unverified here. If only Windows is available, inspect official supported alternative target-image build route or owner-approved Ubuntu VM; do not dual-boot or partition automatically. Check permissions/licenses. Consult https://qnx.github.io/codelabs/setup-qsti-qemu-on-ubuntu/index.html .
3. On supported Ubuntu, follow official package install list for actual Ubuntu release. Install QSTI package com.qnx.qnx800.quickstart.qemu through QSC; unpack using its supplied script. Follow https://www.qnx.com/developers/docs/qnxeverywhere/com.qnx.doc.target_images/topic/qsti_qemu/getting_started.html . Official guide uses source qnxsdp-env.sh and mkqnximage --run from unpacked image folder. Verify environment path, package version and QEMU flags. Start basic graphics; do not upgrade QEMU solely for Vulkan.
4. Capture guest uname -a and IP/transport configuration (redact personal addresses if publishing). Use official codelab to build/run C++ hello and select actual x86_64 toolchain variant. Record full compiler command, executable target architecture, guest stdout and exit. Do not guess qcc variant; inspect installed toolchain.
5. Implement minimal native message exchange with server process and timeout, then host-guest networking. Only local/private interfaces; document verified address/port mapping. Use allowed target deployment method (e.g. documented SSH if configured); do not assume root credentials. Avoid publishing target private keys.
6. Probe guest monotonic clock, actual priority/scheduling permission and trace availability; never elevate privileges without need/permission.

## Host simulation
Create isolated Python environment and install a pinned MuJoCo package after checking compatible Python version. Begin with headless articulated model and a minimal contact/command feedback smoke test. Record installed versions and hashes, then lock requirements. Reference https://mujoco.readthedocs.io/en/stable/computation/ and API docs. Prefer CPU headless. Use CMake/CTest for portable core and QNX cross-build; pytest for simulation/transport; Node tooling only after core working. Pin actual working versions; do not invent lockfiles.

## Troubleshooting
- QEMU won't boot: verify official host OS, image unpack, disk space, architecture, virtualization/permissions and QEMU logs. Ask owner before system changes. Fall back to supported Ubuntu route if possible.
- Compiler missing: source actual SDK env, inspect qcc variants and license status, verify target architecture; capture error.
- Can't reach guest: check actual network mode, IP and local firewall, bind/forward only the necessary private port; do not disable firewall globally.
- Slow machine: minimize VM resources as supported, use headless physics, no browser dev server during profiling, record scheduling/clock details. Don't represent lockstep as real-time.
- QNX unavailable: label host-only runs and work portable tests/model while resolving; never pass G0 or submit host work as native.
- Model falls or forces invalid: validate physics/frames and reference driver first; reduce scope to disclosed supported transfer.
- Reproduce cleanly: record install source, package/version, exact commands, code SHA, exit codes, environment and caveats. Update actual build/run README when G0/G5 complete.
