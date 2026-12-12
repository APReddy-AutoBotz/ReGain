# Third clean-host session · 5 December 2026

**Gate A failed on CPU and available memory.** From 07:16:22 to 07:16:54 IST, the gate collected all required telemetry, including 30 seconds of CPU counters. CPU averaged 23.39% against a requirement of less than 20%. Windows had 4,925,206,528 of 16,857,817,088 physical bytes available, or 29.22%. That is 126.0 MiB short of the 30% minimum. The gate exited 1. No native session launched and no gate was retried. [Raw measurements](host-A.json) · [Session registration](session.md)

| Block | Host gate | Check | Attempted | Passed | Native failures by class |
| --- | --- | --- | ---: | ---: | --- |
| A · T26 over SSH stdio | FAIL on CPU and memory | BLOCKED | 0 matrices | 0 | 0 in every class |
| B · T34 paired diagnostics | NOT RUN | NOT RUN | 0 fixtures | 0 | 0 in every class |
| C · Video-path soak | NOT RUN | NOT RUN | 0 of 60 transfers | 0 | 0 in every class |

## Three admission samples

| Session (IST) | Mean CPU, required <20% | Available memory, required ≥30% | Gate A |
| --- | ---: | ---: | --- |
| [4 Dec, 22:14](../20261204-clean-host/report.md) | 17.85% | 26.99% | FAIL on memory |
| [4 Dec, 23:08](../20261204-clean-host-02/report.md) | 36.61% | 35.71% | FAIL on CPU |
| [5 Dec, 07:16](host-A.json) | 23.39% | 29.22% | FAIL on both |

The largest individual working sets were Memory Compression (678.5 MiB), Codex (608.6 MiB), ChatGPT (552.1 MiB), vmmemWSL (417.6 MiB) and SearchIndexer (390.3 MiB). The CPU counters cover the host as a whole. Per-process CPU consumption was not measured. The host used the Balanced power scheme with effective overlay `ded574b5-45a0-4f42-8737-46345c09c238`. WSL reported 1,015,689,216 bytes in use (total minus available). QNX uptime from the guest's own clocks was 1 day, 10 hours and 54 minutes. [All 15 processes, power mode, WSL and guest readings](host-A.json)

Across the three clean-host sessions, zero native trials reached admission. There is still no idle-host outcome to compare with the last-polish pre-READY failure at scored session 65 or the 0.602-second first T34 read. [Last-polish native attempts](../20261204-last-polish/native/report.md)

## Commands and exits

Branch `codex/clean-host-rerun`. The frozen protocol is at `b959991`. Third-session registration `95012ac` precedes the sample.

| Action | Command | Exit |
| --- | --- | ---: |
| Register session 3 | `git add -- evidence/final/20261205-clean-host-03/session.md`, `git diff --cached --check`, `git commit -m "Register the third clean-host session before admission"` | 0 each |
| Guest prerequisite before owner sign-in | `D:\ReGain\.venv\Scripts\python.exe -B -m studio.guest check` | 1 |
| Gate A after owner sign-in | `D:\ReGain\.venv\Scripts\python.exe -X utf8 -B -` with the [original measurement program](../20261204-clean-host/host-A-command.md) on standard input. The output root was `evidence/final/20261205-clean-host-03/`. The guest uptime query exited 0. | 1 |
| T26 SSH stdio | No launch. The guard required a successful exit and a passing receipt on all checks. | NOT RUN |

Owner review is pending on [PR #23](https://github.com/APReddy-AutoBotz/ReGain/pull/23). No guest-console action is needed.
