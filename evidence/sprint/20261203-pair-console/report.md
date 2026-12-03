# Paired device read and kernel trace

**PASS, 3 December 2026.** The owner registered the session-bound resource manager and armed QNX tracelogger at the guest console. The unprivileged diagnostic fixture then ran X2 right-to-left in the supported planar model, with a left-policy kill immediately before cycle 41. Three reads through `cat /dev/regain/status` matched the native decisions. The trace records the left disconnect between the two adjacent pair decisions. [Device reads](native/device-reads.json) · [Decoded excerpt](trace-excerpt.txt)

| Cycle | Status reported by the device | Raw native decisions |
| --- | --- | --- |
| 35 | Left ACTIVE (0), right ACTIVE (0) | Both APPROVED |
| 41 | Left DEGRADED (8), right ACTIVE (0) | Left DEGRADED_APPROVED, right APPROVED |
| 65 | Left DEGRADED (8), right ACTIVE (0) | Left DEGRADED_APPROVED, right APPROVED |

Numbers in parentheses are reason codes. The native supervisor owns the fallback. The program at `/dev/regain/status` only reads the published state. Ordinary right-ankle approvals continued for all 260 cycles. The left ankle had 40 ordinary approvals and 220 degraded approvals. The trial completed 1,040 solver steps and reproduced both the initial and final integration-state digests of the original kill-left trial. The right foot’s peak resultant force was 269.8252948264277 N. [Native decisions](native/cycles.jsonl.gz) · [Run metrics](native/results.json) · [Original measurements](../../v2/20261201-stage-d/faults/two-f-kill-left-1.json)

The guest logger exited 0 after a requested four-second capture. The binary has 7,782,362 bytes and SHA-256 `32681c0248a8ebd2f236b9e3183f173abb303692037a91722b5fdf2e84795b0f`. QNX traceprinter 1.02 decoded 488,243 lines. The first and last timestamped events span 4.17537 seconds at the frequency recorded in the trace header. At decoder line 20518 both ankles still have ordinary approval on cycle 40. Line 22555 reports the disconnect at the last processed sequence, 40. Line 22984 records the next pair on cycle 41, with left status 5 and right status 2. This run includes diagnostic reads and tracing and is excluded from timing results. [Original capture](native/capture.kev) · [Decoder digest, timestamp span and line numbers](readback.json) · [Executable digests and host conditions](native/manifest.json)

## Reproduction

The host ran branch `codex/submission-sprint`; its protocol and guest binaries matched the committed freezes. The console helper copies the deployed executable into a root-owned directory and verifies its SHA-256 before registering the read-only manager for `two-diag-v2`. The manager drops its operating-system privileges after registration. For another trace use fresh root and trace paths and the corresponding trace label. [Reviewed console helper for this capture](arm-qnx.sh) · [Native fixture](../../../experiments/two_diagnostics.py) · [Guest launch and registration guide](../../../docs/19-two-prosthesis-preview.md#reproduce-on-the-prepared-installation)

On Windows, using the pinned Python environment, this fixture command exited 0 and reported `PASS 3 status reads completed`. Supply a fresh output directory for another run. In Ubuntu with the licensed QNX SDP environment sourced in Bash, `traceprinter -f` on the capture exited 0. The full decoder output has SHA-256 `eece967e43f89b06f73971a59d52e882fe6b197f55e2146cc1a33cadfcdabf72`. Only the relevant decoded lines accompany the original trace.

```powershell
..\v2-clean-20261201\.venv\Scripts\python.exe -B -m experiments.two_diagnostics evidence/sprint/20261203-pair-console/native --owner-condition 'Dedicated local QEMU guest, separate diagnostics and trace run; no timing benchmark claimed.' --trace-label sprint3pair
```
