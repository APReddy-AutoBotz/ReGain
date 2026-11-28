# G0-A host inventory, November 28, 2026

**BLOCKED.** This HOST-ONLY run detected an existing WSL2 Ubuntu host and measured its KVM access. The QNX SDK and a usable guest remained undiscovered. T01 (R-01), T14 (R-15) and native portions of T03, T09 and T16 are **NOT RUN**. Native observations, timeouts, priorities, QNX trace samples and approved commands collected: zero. [Manifest](run-manifest.json)

From the repository root, PowerShell ran the following commands. Launch probes ran in the local host context after sandbox access failed. Both inventory scripts report probe-specific results even when an optional capability is absent.

| Command | Exit | Observed output |
|---|---:|---|
| `pwsh -File scripts/g0-windows-inventory.ps1` | 0 | i7-13620H, 16 logical processors, 16 GiB installed RAM, Windows x64 build 26300.9974, Git 2.52.0.windows.1, Python 3.12.9, QNX tools absent from PATH. [Raw Windows output](windows-inventory.txt) |
| `where.exe qcc` | 1 | `INFO: Could not find files for the given pattern(s).` |
| `wsl --status` | 0 | Default distribution Ubuntu, default version 2 |
| `wsl --list --verbose` | 0 | Ubuntu and docker-desktop running, both version 2 |
| `wsl -d Ubuntu -- sh /mnt/d/ReGain/scripts/g0-wsl-inventory.sh` | 0 | Ubuntu 24.04.3 LTS, WSL kernel 6.6.87.2, missing QEMU/QNX tools, zero running QEMU system processes. [Raw Ubuntu output](ubuntu-inventory.txt) |
| KVM API probe inside that script | 1 | `PermissionError: [Errno 13] Permission denied: '/dev/kvm'` while opening the device. KVM capability beyond access is unknown. |

PowerShell captured each script's stdout/stderr through `2>&1 | Tee-Object -FilePath <artifact>` and propagated its process exit with `exit $LASTEXITCODE`. The Windows virtualization feature query returned False while WSL2 was running. These observations leave firmware settings and the feasibility of nested guests unresolved. The virtual disk's reported capacity in Ubuntu does not measure free space on the backing Windows drive.

Initial sandboxed `wsl --list --verbose` exited 1 with `Wsl/E_ACCESSDENIED`. CIM host queries for Win32_OperatingSystem, Win32_ComputerSystem, Win32_Processor and Win32_LogicalDisk exited 1 with `Access to a CIM resource was not available to the client.` The host-context retry reported `Provider not found`. A sandboxed Windows inventory also encountered Win32 error 5 reading installed RAM and denied access to the uninstall registry. The recorded host-context inventory uses the Windows registry, memory/kernel APIs and drive-capacity APIs. An exploratory inline WSL shell command lost quoting across shells and returned empty tool names. Only the checked-in script's results were used.

Owner action and documented routes are in the [QNX worksheet](../../docs/qnx8-api-ref.md). Assess licensed setup by November 29 and escalate unresolved boot or compiler access by November 30. The December 5 native loop depends on this gate. Reviewer pending.
