# Ubuntu WSL2 virtualization and QNX setup

**HOST-ONLY.** On November 28 the owner reported a deployed noncommercial SDP 8.0 license. The initial repeat inventories found no QSC, SDK, compiler or guest in the checked Windows and Ubuntu locations. The QNX Linux installer was then obtained through the owner's browser and installed under the regular Ubuntu account. A WSLg window titled “Log in to myQNX” was observed. The installer download and a local executable establish different facts from access to the licensed SDK and a guest boot.

| Actual command or action | Exit or observation |
|---|---|
| `pwsh -File scripts/g0-windows-inventory.ps1`; `wsl -d Ubuntu -- sh /mnt/d/ReGain/scripts/g0-wsl-inventory.sh` | Both exited 0. Regular user device access still returned errno 13 before the group change. |
| `wsl -d Ubuntu -- python3 /mnt/d/ReGain/scripts/probe-wsl-kvm.py` before group change | Exit 1. VMX exposed, nested parameter Y, device group kvm, mode 0660, effective group absent, open denied. |
| Same command with `-u root` | Exit 0. API version 12, empty KVM VM created and closed. This ran outside the Windows tool sandbox. |
| `apt-get -s --no-install-recommends install qemu-system-x86 qemu-utils` | Exit 0. Proposed 24 new Ubuntu packages. |
| Approved WSL-root `apt-get -y --no-install-recommends install qemu-system-x86 qemu-utils` | Exit 0. Fetched 19.1 MB. Ubuntu installed its QEMU KVM service as part of these packages. |
| Approved WSL-root `usermod -a -G kvm <regular Ubuntu user>` | Exit 0. A fresh normal-user process had the group, read API version 12 and created and closed an empty VM (exit 0). |
| `wsl -d Ubuntu --exec python3 /mnt/d/ReGain/scripts/probe-qemu.py` | Exit 0. Diskless, networkless QEMU reported running with KVM enabled and separately with TCG selected. An SVM CPUID warning appeared on Intel. [Raw output](probes.txt) |
| SHA-256 and published size/MD5 checks of the owner-downloaded Linux installer | Exit 0. QSC 2.0.4 build 202501021438, 104701288 bytes, published MD5 `bca161a97ab3e14189cf8e7c8227fb7d`, measured SHA-256 `5695a0ec8a1fd91840753b2cba86a9325f6052d4f69c757166cc61b09bcbe507`. The initial Windows-to-Linux path conversion failed before launch (exit 1). The corrected mounted path launched the installer (exit 0). [Vendor metadata](https://www.qnx.com/download/feature.html?programid=79441) |
| Launch installed QSC executable from a new Windows Terminal WSL session | Launch exit 0. Software Center and its private sign-in window appeared on the desktop. |
| Installed `qnxsoftwarecenter_clt -listAccessible` | Exit 0. The local catalog returned the baseline `com.qnx.qnx800`, patch sets 802 through 806 and Momentics. The QEMU quick-start package did not appear in this pre-baseline query. |
| Installed `qnxsoftwarecenter_clt -listInstalled` | Exit 0 with empty output. No SDK environment script was found in the Ubuntu user's installation tree at this point. |

The ordinary user's permission failure and the successful privileged check identify a local group-access issue. QEMU machine startup now works as the regular user. The original Windows feature probe and sandbox WSL denial did not establish a firmware fault. The VM probes used 64 MiB, one virtual CPU and no QNX disks. QNX guest identity, T01 IPC, target scheduling, T14 trace and native T03 remain NOT RUN at this checkpoint. [Native queue](../../../docs/qnx8-api-ref.md)
