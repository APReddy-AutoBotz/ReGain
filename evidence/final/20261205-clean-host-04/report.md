# Host cleanup and fourth clean-host gate · 5 December 2026

Eight local ReGain preview servers were closed before the test. After a quiet minute, gate A measured **32.64% CPU** and **26.15% available physical memory**. Both admission checks failed. The gate exited 1 before T26 launched. [Gate measurements](host-A.json) · [Session registration](session.md)

## What was closed

| Local service | Ports | Action |
| --- | --- | --- |
| ReGain workbenches | 8765, 8773, 8799, 8803, 8811 | Four held terminal runs and one was idle. Exported all four runs and verified their session IDs, sample counts, ZIP integrity and SHA-256 digests before shutdown. The five workbenches acknowledged shutdown. |
| Static preview servers | 8772, 8798, 8810 | Confirmed the launch paths, listener PIDs and absence of established clients. Stopped the three Python HTTP preview workers. |

Socket checks confirmed all eight ports were closed. The four ZIPs are stored locally in `runs/20261205-clean-host-prep/`. They contain three completed transfers (260 samples each) and one faulted transfer (41 samples). [Cleanup receipts, export names and hashes](preparation.json)

The process inventory showed that the ChatGPT desktop app was the ancestor of the active Codex process. It stayed open along with the guest and Windows services. The QNX sign-in check passed after cleanup. A short pre-cleanup diagnostic ranked processes by working set and observed CPU, separately from gate A. No per-process CPU was measured in the official gate.

## Admission and block counts

| Block | Gate | Test | Attempted | Passed | Native failures by class |
| --- | --- | --- | ---: | ---: | --- |
| A · T26 SSH stdio | FAIL on CPU and memory | BLOCKED | 0 matrices | 0 | 0 in every class |
| B · T34 paired diagnostics | NOT RUN | NOT RUN | 0 fixtures | 0 | 0 in every class |
| C · Video-path soak | NOT RUN | NOT RUN | 0 of 60 transfers | 0 | 0 in every class |

The 30-second CPU measurement took place at 07:27 IST. CPU must average less than 20%. Windows had 4,408,078,336 of 16,857,817,088 physical bytes available, 619.2 MiB short of the 30% minimum. The largest individual working sets were Memory Compression (694.2 MiB), Codex (607.8 MiB), ChatGPT (475.8 MiB), vmmemWSL (412.3 MiB) and SearchIndexer (399.3 MiB). These figures do not identify the CPU users during the gate.

Windows reported the Balanced scheme with effective overlay `ded574b5-45a0-4f42-8737-46345c09c238`. WSL used 1,022,144,512 bytes calculated as total minus available. Its Windows working set was 432,377,856 bytes. QNX uptime from its own timestamps was 1 day, 11 hours, 4 minutes and 53 seconds. [Original guest reply and all 15 working sets](host-A.json)

| Session | Mean CPU | Available memory | Admission |
| --- | ---: | ---: | --- |
| [First](../20261204-clean-host/report.md) | 17.85% | 26.99% | FAIL on memory |
| [Second](../20261204-clean-host-02/report.md) | 36.61% | 35.71% | FAIL on CPU |
| [Third](../20261205-clean-host-03/report.md) | 23.39% | 29.22% | FAIL on both |
| Fourth, after cleanup | 32.64% | 26.15% | FAIL on both |

These samples occurred at different times with other host workloads uncontrolled. The difference between samples cannot quantify the effect of closing the previews. There is still no admitted clean-host T26 result to compare with the original session-65 failure. [Last-polish native attempts](../20261204-last-polish/native/report.md)

## Commands and exits

Branch `codex/clean-host-rerun`, protocol commit `b959991`, session registration `f08dc85`.

| Command | Exit | Observation |
| --- | ---: | --- |
| Workbench `GET /api/live`, terminal `GET /export/live.zip`, then `python -B -m studio.server --stop --port PORT` | 0 per workbench | Terminal exports matched the state before shutdown. |
| PowerShell `Stop-Process -InputObject $process` on the three verified static preview workers | 0 | Each exited. The listener and parent checks are summarized above. |
| Python ZIP checks and loopback socket checks on all eight ports | 0 | Four valid archives, eight closed listeners. |
| `D:\ReGain\.venv\Scripts\python.exe -B -m studio.guest check` | 0 | QNX 8.0.0 online with the pinned controller digest. |
| `D:\ReGain\.venv\Scripts\python.exe -X utf8 -B -` with the [original gate program](../20261204-clean-host/host-A-command.md) | 1 | Ran once using the fourth session's evidence root after 60 seconds of settling. |
| T26 SSH stdio command | NOT RUN | Zero native launches. |

Owner review is pending on [PR #23](https://github.com/APReddy-AutoBotz/ReGain/pull/23).
