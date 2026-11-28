# QNX 8.0 host route and native evidence

**G0-A BLOCKED, 2026-11-28 IST.** Ubuntu Software Center installed SDP baseline `8.0.0.00141` and QEMU QSTI `0.5.0.00050`. GCC 12.2.0 cross-built five native x86_64 executables. The stock image booted to a serial login under KVM and exposed SSH on a private loopback forward. Authenticated guest identity and native process execution remain pending. [Setup and package evidence](../evidence/g0-a/20261128-wsl-qemu/report.md) · [Boot observations](../evidence/g0-a/20261128-wsl-qemu/boot.txt)

## Getting to the first native run

1. In the authenticated QNX Software Center, verify access to SDP 8.0 (`com.qnx.qnx800`) and the QEMU quick-start image (`com.qnx.qnx800.quickstart.qemu`). Record only accessible or installed package IDs and versions. Redeployment of the owner's license is unnecessary unless QNX reports an entitlement problem. [Official QSC installer](https://www.qnx.com/download/feature.html?programid=79441) · [SDP installation guide](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.qnxsdp.quickstart/topic/install_host.html)
2. First local attempt uses Ubuntu 24.04.3 under WSL2 with x86-64 QEMU 8.2.2 and KVM. The regular user created an empty KVM VM after the approved group change. QEMU's QMP interface reported a running machine in both KVM and TCG modes. Software emulation remains a fallback if the licensed image encounters an accelerator-specific issue. QNX documents Ubuntu Desktop for its QEMU image. Actual QSTI boot under WSL2 remains a separate test. The Self-Hosted Developer Desktop is included in the QEMU QSTI and may help guest-side diagnosis after boot; G0-A still requires an actual host cross-build. [QSTI requirements](https://www.qnx.com/developers/docs/qnxeverywhere/com.qnx.doc.target_images/topic/qsti_qemu/about.html) · [QSTI launch](https://www.qnx.com/developers/docs/qnxeverywhere/com.qnx.doc.target_images/topic/qsti_qemu/getting_started.html) · [Developer Desktop](https://qnx.com/developers/docs/qnxeverywhere/com.qnx.doc.qdd/topic/about.html)
3. For native feasibility on this Windows host, QNX documents generated x86-64 guests using VMware or VirtualBox. Either requires an available virtualization product and owner-approved installation or configuration. Use the SDK release's local setup script, then verify the installed image generator options from the initialized shell. The Windows host and QEMU are a different combination from the ones in QNX's support table. The hackathon submission instructions explicitly name hardware or QEMU. Confirm acceptance before relying on another VM for submission. [Supported combinations](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/m/mkqnximage.html) · [QNX SDP host requirements](https://developers.qnx.com/developers/docs/relnotes8.0/com.qnx.doc.release_notes/topic/8.0.6_prod_release_notes/8.0.6_rn.html) · [Competition rules](https://qnx.devpost.com/rules)

## Reproduce this host and target start

In the installed Ubuntu SDK shell, from the project root, run:

```sh
. ~/qnx800/qnxsdp-env.sh
qcc --version
qcc -V
q++ -V
sh scripts/build-qnx.sh
```

The installed stock archive contains a 50.8 GB raw disk. This host used a sparse file on the project drive. In Windows PowerShell, from the repository root, use a fresh ignored destination:

```powershell
$parts = (& wsl -d Ubuntu --exec sh -c 'wslpath -w "$HOME/qnx800/images/qemu"').Trim()
.\.venv\Scripts\python.exe scripts/unpack-qsti-disk.py $parts private/qsti-runtime
```

Start the guest as the normal Ubuntu user. The state directory must be fresh and reside on the Ubuntu filesystem. A separate private overlay preserves the vendor disk. Open a second Ubuntu terminal for the interactive console.

```sh
cd /mnt/d/ReGain
python3 scripts/run-qsti.py private/qsti-runtime/disk-qemu ~/.local/state/regain/my-qsti --ssh-port 45222
# In a second Ubuntu terminal from the same repository:
python3 scripts/qsti-console.py ~/.local/state/regain/my-qsti/serial.sock
```

Detach from the serial terminal with Ctrl+]. The terminal forwards operator input directly to the guest. Its session carries no myQNX account data. Check the guest's public SSH host key on the private serial console before deployment or replay. The [boot record](../evidence/g0-a/20261128-wsl-qemu/boot.txt) identifies the observed bootloader, serial prompt and SSH banner.

## Native verification queue

| Item | Local status | Evidence required |
|---|---|---|
| Target and compiler | Cross-build PASS · guest execution NOT RUN | SDP 8.0.0.00141, GCC 12.2.0. All five native executables request `/usr/lib/ldqnx-64.so.2`. Guest uname and hello output pending. [Build flags and stdout](../evidence/g0-a/20261128-wsl-qemu/cross-build.txt) |
| T01 request/reply and timeout | NOT RUN | Native MsgSend/MsgReceive/MsgReply, independent bounded wait, timeout result and guest monotonic elapsed time |
| T01 host replay | NOT RUN | Versioned golden observation over verified private transport, returned computed value and matching sequence, host RTT |
| Effective priorities | NOT RUN | Actual scheduling permissions, configured and effective values during IPC, inheritance behavior |
| T14 kernel trace probe | NOT RUN | Tracer presence, privilege and a short native trace or observed limitation |
| T03 integrated causality | NOT RUN | Approved QNX command and subsequent MuJoCo state |

First capture the guest identity and compile/deploy a native hello with the installed QNX 8 reference. Then test the channel API and timeout before using the golden fixture. The host token is opaque in the guest. Record target compute and host round-trip times using their respective monotonic clocks. [QNX ChannelCreate reference](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/c/channelcreate.html)

The [native process and IPC probe](../controller/qnx/ipc-smoke.md), [exact-fixture replay](../controller/qnx/replay.md), [event-driven supervisor](../controller/qnx/supervisor_service.md) and [native controller session](../controller/qnx/native-loop.md) include build prerequisites and expected evidence. The [build script](../scripts/build-qnx.sh) cross-compiles five x86_64 executables including the standalone supervisor fault probe and the controller session. The [paired host probe](../experiments/native_authority.py) requires guest deployment and a console-verified private transport.
