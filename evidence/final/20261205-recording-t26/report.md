# Recording-conditions T26 over SSH · 5 December 2026

**PASS on the sole attempt.** The frozen T26 SSH stdio runner completed 10 conditioning and 120 scored native sessions, with zero failed sessions. Independent replay matched 35,200 native approvals, 140,800 physics substeps and all 130 terminal states. The runner exited 0 in 457.875 seconds, including replay. [Native matrix](A/t26-stdio/results.json) · [Replay receipt](A/t26-stdio/equivalence.json)

## Host conditions and scope

Immediately before the first native session, Windows averaged **27.83% CPU** over 30 seconds. At the end of the sample **4,750,630,912 of 16,857,817,088 physical bytes were available (28.18%)**. The sample started at 07:35:39 IST. CPU was calculated from total Windows kernel, user and idle tick deltas. Available physical bytes came from GlobalMemoryStatusEx. Both metrics were recorded as observations under the [protocol amendment](../../../experiments/clean-host-rerun-protocol.md). [30 raw intervals, timestamps and memory reading](host-conditions.json)

The one-prosthesis T26 matrix ran on the owner's recording workstation as configured. Active video capture was not verified. The CPU and memory figures describe the pre-run sample. T34 and the video-path soak were outside this amendment. The four earlier [clean-host admission results](../20261205-clean-host-04/report.md) retain their original interpretation.

## Outcome

| Check | Result | Evidence |
| --- | --- | --- |
| Guest identity and frozen controller | PASS. QNX 8.0.0 returned the pinned controller SHA-256 `cf126f7f5da7f77c9169ccc5b5e92fbebf4bdbf36fff336b1bd59671e2542264`. | [Manifest](A/t26-stdio/manifest.json) |
| T26 native matrix | PASS. All 130 sessions reached READY and completed. Matched initial states and repeatable metrics both passed. The runner used its original 20 s startup deadline and 1 s host interval watchdog. | [Per-session receipts](A/t26-stdio/sessions.jsonl) · [Measured results](A/t26-stdio/results.json) |
| T26 command equivalence | PASS. All 35,200 approved commands matched. | [Equivalence receipt](A/t26-stdio/equivalence.json) |
| T26 physics equivalence | PASS. Replay checked 35,200 observations, 140,800 substeps, 130 final states and 10 conditioning snapshots, with zero stopped requests. | [Physics readback](A/t26-stdio/equivalence.json) |

The runner passed scored session 65, where the first last-polish attempt had stopped before READY. The last-polish retry also passed. This single recording-conditions run does not establish the cause of the earlier failure or a failure rate under recording load. [Last-polish native records](../20261204-last-polish/native/report.md)

## Commands and exits

Branch `codex/clean-host-rerun`. Amendment commit `4aaa76c9ab2653854894108f7c93cbbfb524033d` was committed and pushed before the sample and is the SHA in the native manifest.

| Action | Command | Exit |
| --- | --- | ---: |
| Preregister amendment | `git diff --cached --check`, `git commit -m "Preregister T26 under recording conditions with descriptive host metrics"`, `git push origin codex/clean-host-rerun` | 0 each |
| Check native sign-in and digest | `D:\ReGain\.venv\Scripts\python.exe -B -m studio.guest check` | 0 |
| Run the full matrix and replay once | Command below, 07:36:09–07:43:47 IST | 0 |

```powershell
D:\ReGain\.venv\Scripts\python.exe -B -m experiments.role_equivalence evidence/final/20261205-recording-t26/A/t26-stdio --transport stdio --owner-condition "Recording workstation as configured by owner. CPU and available memory recorded in host-conditions.json. No resource admission thresholds."
```

[Command receipt](A/command.json) · [Runner stdout](A/runner.stdout.txt) · [Runner stderr](A/runner.stderr.txt) · [Native stderr by session](A/t26-stdio/native/) · [Host timestamps for runner messages](A/host-messages.jsonl)
