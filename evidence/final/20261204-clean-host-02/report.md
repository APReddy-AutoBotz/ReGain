# Second clean-host session · 4 December 2026

**Gate A failed on CPU.** Windows averaged 36.61% CPU over 30.015 seconds. The protocol requires less than 20%. Available physical memory passed at 35.71% (6,019,624,960 of 16,857,817,088 bytes). The gate ran once, from 23:08:35 through 23:09:08 IST. It exited 1 before launching the native matrix. [Raw host and guest telemetry](host-A.json) · [Session registration](session.md)

| Block | Host gate | Check | Attempted | Passed | Native failures |
| --- | --- | --- | ---: | ---: | ---: |
| A · T26 over SSH stdio | FAIL on CPU | BLOCKED | 0 matrices | 0 | 0 |
| B · T34 paired diagnostics | NOT RUN | NOT RUN | 0 fixtures | 0 | 0 |
| C · Video-path soak | NOT RUN | NOT RUN | 0 of 60 transfers | 0 | 0 |

The largest individual working sets were Windows Memory Compression (683.0 MiB), Codex (529.9 MiB), ChatGPT (515.2 MiB), vmmemWSL (291.9 MiB) and Explorer (273.3 MiB). The sample measures CPU for the whole host and cannot attribute that activity to a particular process. Windows used the Balanced power scheme with effective overlay `ded574b5-45a0-4f42-8737-46345c09c238`. WSL reported 1,029,222,400 bytes in use (total minus available). Uptime from the guest's own timestamps was 1 day, 2 hours, 47 minutes and 22 seconds. [All 15 processes, power, WSL and QNX readings](host-A.json)

| Gate A | Mean CPU (required <20%) | Available physical memory (required ≥30%) | Result |
| --- | ---: | ---: | --- |
| First session, 22:14 IST | 17.85% | 26.99% | FAIL on memory |
| Second session, 23:08 IST | 36.61% | 35.71% | FAIL on CPU |

Both sessions ended at admission. Neither produced a clean-host T26 or T34 outcome to compare with the earlier startup timeout or stale first read. [First clean-host gate](../20261204-clean-host/report.md) · [Original last-polish attempts](../20261204-last-polish/native/report.md)

## Commands and exits

Branch `codex/clean-host-rerun`. Protocol `b959991`, first-session evidence `d806d09`, second-session registration `7adfb6e`.

| Command | Exit | Result |
| --- | ---: | --- |
| `git add -- evidence/final/20261204-clean-host-02/session.md`, `git diff --cached --check`, `git commit -m "Register the owner's second clean-host session"` | 0 each | Registered the new evidence root before admission. |
| `D:\ReGain\.venv\Scripts\python.exe -B -m studio.guest check` | 0 | QNX 8.0.0 online. The frozen production controller digest matched. |
| `D:\ReGain\.venv\Scripts\python.exe -X utf8 -B -` with the [recorded gate program](../20261204-clean-host/host-A-command.md) on standard input | 1 | The sole input change was the output root, `evidence/final/20261204-clean-host-02/`. All required telemetry was present. |
| Frozen T26 SSH stdio command | NOT RUN | The launcher requires a successful gate exit and a PASS receipt with every check satisfied. |

Owner review is pending on [PR #23](https://github.com/APReddy-AutoBotz/ReGain/pull/23). No guest-console action is needed.
