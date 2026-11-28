# QNX native feasibility and feedback â€¢ November 29, 2026 IST

**G0-A passed on QNX 8.0.0 x86_64 under QEMU/KVM. T03 passed for the paired one-interval physics test.** The Windows host ran MuJoCo 3.3.7. The guest ran the controller and its independent supervisor. G2 remains in progress.

| Measurement | Observed result |
|---|---|
| Licensed SDK and target | Software Center installed SDP `8.0.0.00141` and QEMU QSTI `0.5.0.00050`. Ubuntu 24.04.3 on WSL2 ran QEMU 8.2.2 with KVM as an ordinary user. The Ubuntu virtual disk, SDK, guest image and overlays reside on F:. [Installed packages and boot](../20261128-wsl-qemu/report.md) |
| Build, deploy and OS | GCC 12.2.0 compiled five QNX x86_64 processes/tools with qcc and q++. Guest checks matched all five local ELF byte counts and SHA-256 digests. `uname -a` identified QNX 8.0.0 x86pc x86_64. Native hello exited 0. [Build](../20261128-wsl-qemu/serial-build.txt) Â· [Guest digests](deploy-184023.txt) Â· [Guest OS](priority-corrected-185548.txt) |
| T01 native messaging | The request returned 43. A withheld reply, a blocked send and an empty receive returned ETIMEDOUT with 250 ms budgets. Guest monotonic durations were 250.989, 250.616 and 251.137 ms in the first run. `ipc_smoke` exited 0. [Guest stdout](guest-probes-184302.txt) |
| T01 host fixture | Two native QNX replies preserved the exact 556-byte v1 body identity, CRC-32 `3fb6774c`, sequence 1 and the opaque host token. Guest comparison/checksum times were 11,535 and 9,816 ns. Windows end-to-end times of 1.156 and 0.860 s include WSL launch, SSH and application start/exit. Both host verifiers exited 0. [First success](../20261129-native-ssh-replay-02/stdout.json) Â· [Committed-source repeat](../20261129-native-ssh-replay-03/stdout.json) |
| Scheduling and faults | With inherited priority, the server reported effective priorities 9, 8, 8 across dispatch, proposal acknowledgement and retained ingress reply. With fixed priority it retained 10 at all three points. Both corrected probes exited 0. Approve, hang, stale, cancel, disconnect and unblock each passed in two original runs. [Corrected priority transcript](priority-corrected-185548.txt) Â· [Fault and scheduling analysis](../../g2/guard/native-20261129.md) |
| T14 tracing | The tracer existed. A two-second capture under the ordinary guest account returned exit 255, `Operation not permitted`. No kernel trace was captured. [Attempt and concurrent IPC](guest-probes-184302.txt) |
| T03 native command changes physics | Matched A and passive arms started with the identical MuJoCo integration-state hash. The native supervisor approved âˆ’0.02 and 0, respectively. After four 2.5 ms steps the absolute between-arm differences were 0.0000311949 rad and 0.0043901931 rad/s at the virtual ankle. The repeat reproduced both differences. [First paired run](../../g2/20261129-native-ssh-t03/result.json) Â· [Committed-source repeat](../../g2/20261129-native-ssh-t03-qpc/result.json) |
| Synthetic bilateral comparison at startup | C and C-ablation both approved zero on their first observation, with identical next states. Both advanced one interval. This startup sample measures no bilateral advantage. [First pair](../../g2/20261129-native-ssh-c-mask/result.json) Â· [Repeat](../../g2/20261129-native-ssh-c-mask-qpc/result.json) |

## Commands and timing domains

The build used `sh scripts/build-qnx.sh` in the licensed Ubuntu environment (exit 0). On the Windows host the project-local Python ran the following at source `76215d2`. All three commands exited 0. The guest control socket already belonged to the signed-in local operator. For a different VM replace the runtime name. [Setup and credential-free command examples](../../../docs/qnx8-api-ref.md)

```powershell
.\.venv\Scripts\python.exe -B -m protocol.replay ssh-session --runtime qsti-20261128-a --timeout-s 25
.\.venv\Scripts\python.exe -B -m experiments.native_authority runs/my-t03 --ssh-control-runtime qsti-20261128-a --startup-timeout-s 20 --cycle-timeout-ms 5000 --run-timeout-s 90
.\.venv\Scripts\python.exe -B -m experiments.native_authority runs/my-c-first-interval --pair c-mask --ssh-control-runtime qsti-20261128-a --startup-timeout-s 20 --cycle-timeout-ms 5000 --run-timeout-s 90
```

The initial T03 host duration fields read zero. Python 3.12 used `GetTickCount64` with 15.625 ms resolution on this host. The repeated measurement used `QueryPerformanceCounter` with a reported resolution of 100 ns. The second T03 pair took 3.407 ms for A and 4.917 ms for passive from the host request to approval. Guest service times for those same samples were 243,818 and 171,756 ns from QNX CLOCK_MONOTONIC. These were individual lockstep samples. A paced distribution, stress test and deadline-miss characterization remain outstanding.

## Retained failures

The initial raw binary deployment stopped at byte 2048. A printable, digest-checked deployment then transferred all five binaries. The original default-priority assertion failed twice when the assigned priority followed the sender; the corrected fixture measures effective priority at the intended stages and records assigned priority separately. [Upload failure](deploy-183854.txt) Â· [Original and corrected priority results](../../g2/guard/native-20261129.md)

Three serial fixture attempts failed before a verified reply. A serial T03 attempt stopped before READY and advanced zero physics steps. An initial SSH client invocation also failed before connecting because PowerShell expanded the Ubuntu home path to the Windows home. The successful SSH runs accepted the short Ubuntu runtime name. The original signed-in serial shell was subsequently recovered. [Serial attempts](../20261129-native-serial-replay-03/findings.md) Â· [Serial T03](../../g2/20261129-native-serial-t03-01/result.json) Â· [SSH attempt](../20261129-native-ssh-replay/attempt.txt) Â· [Console recovery](serial-recovery.md)

The 120-transfer six-arm comparison remains a HOST-ONLY study. The prespecified combined benefit criterion failed against local active control and C-ablation in both synthetic profiles. The profiles adjust a configured loading envelope while holding biological mechanics and driver fixed. [Frozen comparative results](../../g2/runner/20261128-matched-v1/report.md)


## Sustained native feedback and host STOP

A separate, single-trajectory check drove C and C-ablation from identical free-pitch Walker states for 120 approvals and 480 physics steps per arm. Both feet first exceeded the observation threshold on cycle 10. The native commands first differed on cycle 11, when C minus C-ablation was âˆ’0.0194419 in normalized command and the next measured right-foot resultant differed by âˆ’2.26173 N. The largest absolute pointwise right-foot resultant difference occurred on cycle 50 (C minus C-ablation âˆ’27.4366 N). The first attempted smoke repeated the first four driver substeps and is retained as an invalid transfer. These are paired trajectory observations; the frozen full-matrix benefit criterion belongs to the separate matched study. [Corrected native run](../../g2/20261129-native-ssh-feedback-02/result.json) Â· [Original attempt](../../g2/20261129-native-ssh-feedback-01/result.json)

A disposable native controller session exited after READY and before the first request. The independent host gate stopped both subsequent attempts, advanced zero steps, and preserved the full MuJoCo integration-state hash. The ordinary guest shell and the VM continued running. This tests loss before a request. Mid-request delivery races and loaded scheduling remain open. [Host STOP evidence](../../g2/guard/native-session-loss-20261129.json)


After recovering the original console, the printable serial route returned the native fixture checksum in 5.11 s (host elapsed, exit 0). The serial physics test stopped at its 8 s host deadline with zero steps. The successful native physics measurements above used the temporary SSH session. The final Windows regression passed 47 tests and the Ubuntu deployment/serial suite passed nine tests. [Serial replay](../20261129-native-serial-replay-04/stdout.txt) · [Serial deadline](../../g2/20261129-native-serial-t03-02/result.json) · [Windows tests](../../g2/windows-native-transport-regression.txt) · [Ubuntu tests](final-serial-adapter-tests.txt)
