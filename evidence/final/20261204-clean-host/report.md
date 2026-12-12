# Clean-host rerun · 4 December 2026

**Gate A failed before the first native launch.** Windows had 26.99% of physical memory available. The required minimum was 30%. Average CPU was 17.85%, below the 20% ceiling. The preregistered stop rule ended the session at 22:14 IST. No gate or trial was retried. [Raw host sample, process list and guest reply](host-A.json) · [Protocol committed before measurement](../../../experiments/clean-host-rerun-protocol.md)

## Results

| Block | Planned | Attempted | Passed | Failed by P1.1 class | Status | Host-condition record |
| --- | ---: | ---: | ---: | --- | --- | --- |
| A · T26, SSH stdio | 1 matrix (10 conditioning, 120 scored) | 0 | 0 | 0 in every class | BLOCKED at admission | [Gate A · FAIL](host-A.json) |
| B · T34, paired diagnostic reader | 1 fixture | 0 | 0 | 0 in every class | NOT RUN | Gate B NOT RUN after gate A stopped the session |
| C · Live workbench X2 soak | 60 transfers (30 TCP, 10 faulted TCP, 20 SSH) | 0 | 0 | 0 in every class | NOT RUN | Gate C NOT RUN after gate A stopped the session |

A pre-READY startup failure requires an attempted native launch. There were zero launches and zero startup failure captures. The guest connection prerequisite initially returned exit 1 before the gate; the owner opened the ordinary guest session and the gate then obtained the guest uptime with exit 0. Root registration was never requested.

## Host conditions

The gate ran from 22:14:04 to 22:14:37 IST. The CPU sample spans 30.0 seconds. Windows reported 4,550,463,488 available bytes of 16,857,817,088 physical bytes, a shortfall of 506,881,639 bytes (483.4 MiB) against the minimum. The active scheme was Balanced. The effective Windows overlay GUID was `ded574b5-45a0-4f42-8737-46345c09c238`. WSL reported 1,031,299,072 bytes in use when calculated as total minus available. Windows reported a 316,878,848-byte working set for `vmmemWSL`. QNX uptime from its own boot and current timestamps was **1 day, 1 hour, 52 minutes, 59 seconds**. [All 30 CPU intervals and original counters](host-A.json)

| Largest Windows process working sets | PID | MiB |
| --- | ---: | ---: |
| claude | 5844 | 617.2 |
| codex | 26392 | 586.8 |
| ChatGPT | 28900 | 582.1 |
| Memory Compression | 4196 | 519.5 |
| explorer | 21196 | 343.2 |

The [raw snapshot](host-A.json) lists all 15 processes individually. Working sets include shared pages. They identify the largest processes at collection time. Reclaimable memory per application was not measured.

## Comparison with last polish

| Check | First last-polish attempt | Last-polish retry | This session |
| --- | --- | --- | --- |
| T26 SSH | FAIL. The first scored session exited 1 during teardown. Scored session 65 hit the host startup deadline before READY, with zero approvals in that session. | PASS. All 35,200 approvals and all 130 final states matched. | BLOCKED before launch |
| T34 | FAIL. After eight approved pairs, the first read was already 601,701,657 ns old, above the 500 ms limit. | PASS. Both ankles read ACTIVE, then STALE after supervisor loss. | NOT RUN |

Last polish recorded 83.1% CPU and 91% memory use in a three-second sample **after** the SSH interruption. This session has no admitted idle-host trial, so it adds no evidence about the cause of either earlier failure. [Original failures, later passes and sampling conditions](../20261204-last-polish/native/report.md)

## Video-path limitation

The frozen two-prosthesis workbench records SSH stdio in its manifest, calls the paired launcher without a transport selector, and that launcher directly executes SSH. This prevents the 40 requested paired TCP transfers on the specified path. The remaining 20 paired SSH transfers use a supported path. The admission stop applied to all 60 planned slots. [Paired workbench](../../../studio/two_live.py) · [Native launcher](../../../protocol/two_guest.py)

## Branch and commands

Branch `codex/clean-host-rerun` starts at PR #22 merge `42fc2072989ba59aebd900e721148ea433c82392`. Protocol commit `b9599919ae712bfceaf30bd67e7edf0714936d3c` precedes the recorded gate.

| Action | Command | Exit |
| --- | --- | ---: |
| Merge the owner's approved head | `gh pr merge 22 --repo APReddy-AutoBotz/ReGain --merge --match-head-commit eb8348fffacf8aa54ee0853c99c2f9a0f0425ef4` | 0 |
| Fetch, verify and fast-forward main | `git fetch origin main`, `git merge-base --is-ancestor eb8348f origin/main`, `git switch main`, `git merge --ff-only origin/main`, `git merge-base --is-ancestor eb8348f main` | 0 each |
| Create the branch | `git switch -c codex/clean-host-rerun main` | 0 |
| Freeze the protocol | `git add -- experiments/clean-host-rerun-protocol.md`, `git diff --cached --check`, `git commit -m "Preregister isolated clean-host checks and video-path soak"` | 0 each |
| Guest prerequisite | `D:\ReGain\.venv\Scripts\python.exe -B -m studio.guest check` | 1, before owner sign-in |
| Gate A | Windows Python via standard input, with no concurrent ReGain build, browser check or native trial. [Exact measurement command](host-A-command.md) | 1, insufficient available memory |
| A, B and C native commands | No launches | NOT RUN |

Owner action is review of the evidence PR. A future measurement would need a separately authorized session with sufficient available memory. No root-console action is needed for this record.
