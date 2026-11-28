# Local development environment and setup runbook

This guide describes planned setup, not a verified installation. Use the official current instructions and record actual versions and errors. Preferred target: x86_64 QNX 8.0 in QEMU; a documented generated QNX 8.0 VM alternative may be used if rule-compliant; host simulation runs on Windows or supported Linux environment. No physical hardware required for the hackathon concept.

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
2. Official QSTI for QEMU is supported on Ubuntu 22.04 or 24.04. Windows SDP host support does not mean this specific QSTI works natively on Windows. Inspect actual tools first. Route A: existing WSL2 Ubuntu 22.04/24.04 if practical; nested virtualization, QEMU acceleration/network/services unverified, not guaranteed by official Ubuntu support. Route B: supported Windows-native SDP and official generated VM route (https://www.qnx.com/developers/docs/8.0/com.qnx.doc.qnxsdp.quickstart/topic/install_host.html and https://www.qnx.com/developers/docs/8.0/com.qnx.doc.qnxsdp.quickstart/topic/create_target_system.html), not Ubuntu-only prebuilt QSTI. Route C: supported Ubuntu host/VM with resources and owner approval. Choose viable route, timebox failures, hard escalation Nov 30. Do not dual-boot or partition automatically. Check permissions/licenses. Consult https://qnx.github.io/codelabs/setup-qsti-qemu-on-ubuntu/index.html .
3. On supported Ubuntu, follow official package install list for actual Ubuntu release. Install QSTI package com.qnx.qnx800.quickstart.qemu through QSC; unpack using its supplied script. Follow https://www.qnx.com/developers/docs/qnxeverywhere/com.qnx.doc.target_images/topic/qsti_qemu/getting_started.html . Official guide uses source qnxsdp-env.sh and mkqnximage --run from unpacked image folder. Verify environment path, package version and QEMU flags. Start basic graphics; do not upgrade QEMU solely for Vulkan.
4. Capture guest uname -a and IP/transport configuration (redact personal addresses if publishing). Use official codelab to build/run C++ hello and select actual x86_64 toolchain variant. Record full compiler command, executable target architecture, guest stdout and exit. Do not guess qcc variant; inspect installed toolchain.
5. Implement minimal native message exchange with server process and timeout, then host-guest networking. Only local/private interfaces; document verified address/port mapping. Use allowed target deployment method (e.g. documented SSH if configured); do not assume root credentials. Avoid publishing target private keys.
6. G0-A probe clock, actual effective priorities/scheduling permissions and tracer/kernel availability. Attempt short trace (~5 s) only with appropriate permissions; record command, artifact and limitations, nonblocking if unsupported. Inspect installed QNX 8 APIs, flags and headers locally. Record exact working compiler/build/IPC references in docs/qnx8-api-ref.md, no proprietary header copies. Never elevate without need/permission.

## Host simulation
Create isolated Python environment and install a pinned MuJoCo package after checking compatible Python version. Independently begin G0-B with pinned licensed existing planar model and headless physics and a minimal contact/command feedback smoke test. Record installed versions and hashes, then lock requirements. Reference https://mujoco.readthedocs.io/en/stable/computation/ and API docs. Prefer CPU headless. Use CMake/CTest for portable core and QNX cross-build; pytest for simulation/transport; Node tooling only after core working. Pin actual working versions; do not invent lockfiles.

## Troubleshooting
- QEMU won't boot: verify official host OS, image unpack, disk space, architecture, virtualization/permissions and QEMU logs. Ask owner before system changes. Fall back to supported Ubuntu route if possible.
- Compiler missing: source actual SDK env, inspect qcc variants and license status, verify target architecture; capture error.
- Can't reach guest: check actual network mode, IP and local firewall, bind/forward only the necessary private port; do not disable firewall globally.
- Slow machine: minimize VM resources as supported, use headless physics, no browser dev server during profiling, record scheduling/clock details. Don't represent lockstep as real-time.
- QNX unavailable: label host-only runs and work portable tests/model while resolving; never pass G0-A or submit host work as native; G0-B remains independent.
- Model falls or forces invalid: validate physics/frames and reference driver first; reduce scope to disclosed supported transfer.
- Reproduce cleanly: record install source, package/version, exact commands, code SHA, exit codes, environment and caveats. Update actual build/run README when G0/G5 complete.
