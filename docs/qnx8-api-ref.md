# QNX 8.0 host route and native evidence

**November 29 native checkpoint.** Software Center installed SDP `8.0.0.00141` and QEMU QSTI `0.5.0.00050` under Ubuntu 24.04.3 on WSL2. The regular guest account verified the digests of five deployed x86_64 executables built using GCC 12.2.0. QNX reported release 8.0.0 and machine x86pc. The CPU architecture from `uname -a` was x86_64. The primary image and live VM storage reside on F:. [Package and build record](../evidence/g0-a/20261128-wsl-qemu/report.md) · [Native measurements](../evidence/g0-a/20261129-native/target-probes.md)

## Getting to the first native run

1. In the authenticated QNX Software Center, verify access to SDP 8.0 (`com.qnx.qnx800`) and the QEMU quick-start image (`com.qnx.qnx800.quickstart.qemu`). Record only accessible or installed package IDs and versions. Redeployment of the owner's license is unnecessary unless QNX reports an entitlement problem. [Official QSC installer](https://www.qnx.com/download/feature.html?programid=79441) Â· [SDP installation guide](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.qnxsdp.quickstart/topic/install_host.html)
2. First local attempt uses Ubuntu 24.04.3 under WSL2 with x86-64 QEMU 8.2.2 and KVM. The regular user created an empty KVM VM after the approved group change. QEMU's QMP interface reported a running machine in both KVM and TCG modes. Software emulation remains a fallback if the licensed image encounters an accelerator-specific issue. QNX documents Ubuntu Desktop for its QEMU image. The installed QSTI booted under WSL2 using KVM. The Self-Hosted Developer Desktop is included in the QEMU QSTI and may help guest-side diagnosis after boot; G0-A still requires an actual host cross-build. [QSTI requirements](https://www.qnx.com/developers/docs/qnxeverywhere/com.qnx.doc.target_images/topic/qsti_qemu/about.html) Â· [QSTI launch](https://www.qnx.com/developers/docs/qnxeverywhere/com.qnx.doc.target_images/topic/qsti_qemu/getting_started.html) Â· [Developer Desktop](https://qnx.com/developers/docs/qnxeverywhere/com.qnx.doc.qdd/topic/about.html)
3. For native feasibility on this Windows host, QNX documents generated x86-64 guests using VMware or VirtualBox. Either requires an available virtualization product and owner-approved installation or configuration. Use the SDK release's local setup script, then verify the installed image generator options from the initialized shell. The Windows host and QEMU are a different combination from the ones in QNX's support table. The hackathon submission instructions explicitly name hardware or QEMU. Confirm acceptance before relying on another VM for submission. [Supported combinations](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/m/mkqnximage.html) Â· [QNX SDP host requirements](https://developers.qnx.com/developers/docs/relnotes8.0/com.qnx.doc.release_notes/topic/8.0.6_prod_release_notes/8.0.6_rn.html) Â· [Competition rules](https://qnx.devpost.com/rules)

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
cd /mnt/f/ReGain
python3 scripts/run-qsti.py private/qsti-runtime/disk-qemu ~/.local/state/regain/my-qsti --ssh-port 45222
# In a second Ubuntu terminal from the same repository:
python3 scripts/qsti-console.py ~/.local/state/regain/my-qsti/serial.sock
```

Detach from the serial terminal with Ctrl+]. The owner signs into the guest development account on that terminal. Software Center handles the separate myQNX license login. For these measurements, deployment and tests reused the owner’s authenticated serial session. The QEMU monitor and serial sockets are private to the local Ubuntu account.

From Ubuntu, deploy the five executables to the signed-in disposable guest. The deployed directory is `/tmp/regain-20261128`. A matching file is reused after digest verification. The deployment preserves any existing file with different content.

```sh
cd /mnt/f/ReGain
python3 scripts/deploy-qnx-serial.py --state-dir ~/.local/state/regain/my-qsti --build-dir build/qnx
```

From the guest console, run the feasibility and supervisor probes. Each invocation starts new processes.

```sh
uname -srm
cd /tmp/regain-20261128
./hello
./ipc_smoke
for trial in approve hang stale cancel disconnect unblock priority; do
    ./supervisor_probe "$trial"
    echo "guest exit $?"
done
./supervisor_probe priority fixed
```

## Native verification

| Measurement | Observed result |
|---|---|
| OS, build and deployment | `QNX 8.0.0 x86pc`. The native hello exited 0. Independently checked the five guest binary lengths and SHA-256 digests. [Build commands](../evidence/g0-a/20261128-wsl-qemu/serial-build.txt) · [Guest receipts](../evidence/g0-a/20261129-native/deploy-184023.txt) |
| Native IPC and bounded timeouts | `ipc_smoke` returned 43 over MsgSend/MsgReceive/MsgReply and exited 0. With a 250 ms request the reply, send, and empty-receive timeout observations were 250.989 ms, 250.616 ms and 251.137 ms respectively. All returned QNX errno 260. [Guest stdout](../evidence/g0-a/20261129-native/guest-probes-184302.txt) |
| Scheduling permission | The UID 1000 client acquired FIFO priority 9. The receiving server's effective priority changed from 10 to 9. The supervisor's initial fixed-channel comparison held its effective priority at 10. [Native probe results and limitations](../evidence/g0-a/20261129-native/target-probes.md) |
| Independent supervisor faults | Guest approve, hang, stale, cancel, disconnect, and unblock smoke cases exited 0 in two runs. The original default-priority test failed twice while comparing the assigned priority with startup priority. [Second transcript](../evidence/g0-a/20261129-native/guest-probes-184352.txt) |
| T14 trace capability | `tracelogger -s 2 -S 1M` started as the ordinary guest user and returned exit 255, `Operation not permitted`. The concurrent IPC probe exited 0. No kernel trace was captured. [Guest trace probe](../evidence/g0-a/20261129-native/guest-probes-184302.txt) |

The native IPC, supervisor and physics paths have separate entry points. [IPC probe](../controller/qnx/ipc-smoke.md) · [Replay protocol](../controller/qnx/replay.md) · [Supervisor architecture](../controller/qnx/supervisor_service.md) · [Native session](../controller/qnx/native-loop.md) · [Physics probe](../experiments/native_authority.py)
