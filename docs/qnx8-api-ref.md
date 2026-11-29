# QNX 8.0 host route and native evidence

**November 29 native checkpoint.** Software Center installed SDP `8.0.0.00141` and QEMU QSTI `0.5.0.00050` under Ubuntu 24.04.3 on WSL2. The regular guest account verified the digests of five deployed x86_64 executables built using GCC 12.2.0. QNX reported release 8.0.0 and machine x86pc. The CPU architecture from `uname -a` was x86_64. The primary image and live VM storage reside on F:. [Package and build record](../evidence/g0-a/20261128-wsl-qemu/report.md) · [Native measurements](../evidence/g0-a/20261129-native/target-probes.md)

## Getting to the first native run

1. In the authenticated QNX Software Center, verify access to SDP 8.0 (`com.qnx.qnx800`) and the QEMU quick-start image (`com.qnx.qnx800.quickstart.qemu`). Record only accessible or installed package IDs and versions. Redeployment of the owner's license is unnecessary unless QNX reports an entitlement problem. [Official QSC installer](https://www.qnx.com/download/feature.html?programid=79441) · [SDP installation guide](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.qnxsdp.quickstart/topic/install_host.html)
2. First local attempt uses Ubuntu 24.04.3 under WSL2 with x86-64 QEMU 8.2.2 and KVM. The regular user created an empty KVM VM after the approved group change. QEMU's QMP interface reported a running machine in both KVM and TCG modes. Software emulation remains a fallback if the licensed image encounters an accelerator-specific issue. QNX documents Ubuntu Desktop for its QEMU image. The installed QSTI booted under WSL2 using KVM. The Self-Hosted Developer Desktop is included in the QEMU QSTI and may help guest-side diagnosis after boot; G0-A still requires an actual host cross-build. [QSTI requirements](https://www.qnx.com/developers/docs/qnxeverywhere/com.qnx.doc.target_images/topic/qsti_qemu/about.html) · [QSTI launch](https://www.qnx.com/developers/docs/qnxeverywhere/com.qnx.doc.target_images/topic/qsti_qemu/getting_started.html) · [Developer Desktop](https://qnx.com/developers/docs/qnxeverywhere/com.qnx.doc.qdd/topic/about.html)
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
| Corrected priority comparison | Inherited effective priorities were 9, 8, 8 across dispatch, proposal acknowledgement and retained ingress. Fixed mode held 10 at all three stages. Both corrected checks exited 0. [Same-guest transcript](../evidence/g0-a/20261129-native/priority-corrected-185548.txt) |
| T01 fixture and T03 physics | Two golden fixture exchanges verified 556 bytes and CRC-32 `3fb6774c`. The two independent paired feedback tests approved −0.02 versus 0 and reproduced the next-state difference. [Native checkpoint](../evidence/g0-a/20261129-native/checkpoint.md) |
| T14 trace capability | `tracelogger -s 2 -S 1M` started as the ordinary guest user and returned exit 255, `Operation not permitted`. The concurrent IPC probe exited 0. No kernel trace was captured. [Guest trace probe](../evidence/g0-a/20261129-native/guest-probes-184302.txt) |

The native IPC, supervisor and physics paths have separate entry points. [IPC probe](../controller/qnx/ipc-smoke.md) · [Replay protocol](../controller/qnx/replay.md) · [Supervisor architecture](../controller/qnx/supervisor_service.md) · [Native session](../controller/qnx/native-loop.md) · [Physics probe](../experiments/native_authority.py)

## Reuse an operator-authenticated SSH connection

Use the guest account supplied for the local QNX target. In Ubuntu, identify the SSH listener as the QEMU loopback forward for this runtime. Compare its Ed25519 fingerprint with the guest console's public host-key fingerprint. Store the verified public key in an owner-only known-hosts file in the runtime directory. The following starts a temporary OpenSSH master. The operator enters the guest password in their terminal. The connection expires after ten idle minutes.

```sh
rt="$HOME/.local/state/regain/my-qsti"
umask 077
ssh-keyscan -T 4 -p 45222 -t ed25519 127.0.0.1 > "$rt/session-host-key.known_hosts"
ssh-keygen -lf "$rt/session-host-key.known_hosts"
# Compare with the fingerprint obtained on the guest before continuing.
ssh -M -S "$rt/session-ssh.sock" -F /dev/null -T -o ControlPersist=10m \
    -o StrictHostKeyChecking=yes -o UserKnownHostsFile="$rt/session-host-key.known_hosts" \
    -o GlobalKnownHostsFile=/dev/null -o ForwardAgent=no -o ClearAllForwardings=yes \
    -p 45222 "$GUEST_USER@127.0.0.1" true
```

From Windows, `.\.venv\Scripts\python.exe -m protocol.replay ssh-session --runtime my-qsti` runs the golden fixture. Use the short runtime directory name to avoid PowerShell expanding an Ubuntu tilde. The physics test accepts `--ssh-control-runtime my-qsti`. Close the master from Ubuntu after testing with `ssh -F /dev/null -S "$rt/session-ssh.sock" -O exit -p 45222 127.0.0.1`. [Results, commands and clock domains](../evidence/g0-a/20261129-native/checkpoint.md)



The recovered serial transport also verified the full 556-byte golden fixture (exit 0, host elapsed 5.11 s). Its feedback trial exceeded the eight-second host deadline and advanced zero steps. Use the tested SSH route for these feedback experiments. The temporary master was closed after testing. [Serial replay](../evidence/g0-a/20261129-native-serial-replay-04/stdout.txt) · [Serial feedback result](../evidence/g2/20261129-native-serial-t03-02/result.json)

The G2 production build ran with FIFO priorities 10 for the supervisor, 9 for ingress and dispatch, and 8 for the policy. The final scheduling matrix compared fixed and inherited channels on one guest vCPU. The standard serial physics launch also passed with the absolute private WSL runtime directory. [Scheduling and compiler details](../evidence/g2/20261129-close/scheduling/report.md) · [Standard launch command](../evidence/g2/20261129-close/production-entry-03-command.txt) · [G2 checkpoint](../evidence/g2/20261129-close/report.md)

### G3 timing measurements

The G3 timing build records the native observation reader, registration guard, policy and proposal guard on QNX CLOCK_MONOTONIC. A separate worker measures its consumed thread CPU time. The host measures release, validated approval and completion of the fourth MuJoCo substep on its performance counter. All four native roles read back guest CPU mask 1. The three loaded sessions measured 42.3–44.2% of one vCPU over their recorded frame spans. [Trial results and per-stage quantiles](../evidence/g3/20261129-native/paced/report.md) · [QNX 8 clock_gettime](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/c/clock_gettime.html) · [QNX 8 ThreadCtl runmask and inherit mask](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/t/threadctl.html)
