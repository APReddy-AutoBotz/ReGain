# Paired diagnostics and video-path transfers · 5 December 2026

**T34 passed once. All 20 paired SSH workbench transfers passed on their first attempt.** All 20 workbench instances closed. At close-out the eight known project ports had no listeners, the Windows process check found no ReGain workbench, preview server, build or test, and the QNX process check found no ReGain controller or reader. [Final checks](close-out.json) · [Per-slot results](C/summary.json)

The [second amendment](../../../experiments/clean-host-rerun-protocol.md) was committed and pushed at `5254f140912f922b2f5189db7ee57951d84ea2be` on `codex/recording-video-path` before either measurement. The branch starts at the T26 evidence commit `dc3c038`. At close-out GitHub still showed PR #23 open, so this follow-up targets its branch. Both blocks ran on the owner's workstation as configured. No concurrent ReGain preview, build, browser suite or host test was identified. Active video capture was not verified.

## B · T34 paired diagnostics

| Check | Attempted | Passed | Failed | Pre-run CPU | Available physical memory |
| --- | ---: | ---: | ---: | ---: | --- |
| Paired reader, fresh snapshot and supervisor loss | 1 | 1 | 0 | 57.90% | 22.80% (3,843,178,496 of 16,857,817,088 bytes) |

The owner registered the verified reader as `final-t34-recording`, PID 25735198. The paired controller digest matched the freeze and the reader digest was `297899947bf93b4651c10373823567c37856a3b9227c3b3d6a8014ecfe6fd400`. An immediate preflight found the registered reader and zero paired controllers. The 30-second host sample began at 08:00:09 IST. [Staging and digests](staging.json) · [Registration](reader-registration.json) · [Isolation](pre-B.json) · [Host sample B](host-B.json)

Both ankles reported ACTIVE at sequence 8 after 32 physics substeps. The frozen fixture identified and stopped its own supervisor (PID 25772064, signal exit 0). Both ankles then reported STALE at a guest age of 2,512,326,718 ns, above the 500 ms limit. The fixture exited 0 in 7.313 seconds. Before C, the registered reader was released by checked PID, executable and session. A guest process query and device check confirmed release. [Raw reads and identities](B/t34-pair/results.json) · [Command receipt](B/receipt.json) · [Reader release](reader-release.json)

## C · Live two-prosthesis SSH workbench

| Slots | Configuration | Attempted | Passed | Failed | Pre-run CPU | Available physical memory |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| R01–R10 | X2, degraded off, no fault | 10 | 10 | 0 | 50.68% | 22.44% |
| R11–R20 | X2, degraded on, left policy stopped | 10 | 10 | 0 | 50.68% | 22.44% |
| **Block C** | **Paired transfers** | **20** | **20** | **0** | **50.68%** | **3,782,193,152 of 16,857,817,088 bytes** |

One 30-second sample preceded the whole block at 08:01:25 IST. CPU and memory were descriptive for both blocks. Each slot used a fresh production `WorkbenchRuns` instance and native session for the same right-to-left transfer, zero offset, restricted profile and fixed 50 ms budget. The workbench session lifecycle ran directly over the production SSH stdio launcher. The measurement harness opened no HTTP server. [Pre-C isolation](pre-C.json) · [Host sample C](host-C.json)

The 20 raw exports contain **5,200 approved paired intervals and 20,800 physics substeps**. Every slot reached READY, completed 260 pairs and 1,040 steps, and recorded native exit 0. Each decision matched its observation's session, sequence and echoed host timestamp. Each four-step advance matched both returned joint commands. There were zero unapproved steps. Slot durations ranged from 20.703 to 66.500 seconds under the 90-second outer limit. [Slot receipts, decisions, closure and archive hashes](traceability.json)

In R01–R10 both ankles remained APPROVED for all 260 intervals. Each R11–R20 export records the left stop request at step 160 and the acknowledged kill before sequence 41. Each left ankle had 40 ordinary approvals and 220 degraded approvals. Each right ankle had 260 ordinary approvals. The complete export for every slot is available as `C/Rxx/workbench-export.json.gz`, alongside its native stderr and terminal receipt. [No-fault example](C/R01/worker-result.json) · [Left-stop example](C/R11/worker-result.json) · [Final slot](C/R20/receipt.json)

### Failure counts by P1.1 class

| P1.1 class | B | C |
| --- | ---: | ---: |
| Guest sign-in unavailable or expired | 0 | 0 |
| Startup before READY | 0 | 0 |
| Host deadline | 0 | 0 |
| Guest-reported error | 0 | 0 |
| Transport error | 0 | 0 |
| Physics abort | 0 | 0 |
| Other | 0 | 0 |

No startup failure triggered a failure capture. There were no retries or replacement slots. All checks cover the observed sessions only.

## Commands and exits

| Action | Command or receipt | Exit |
| --- | --- | ---: |
| Register second amendment | `git diff --cached --check`, `git commit -m "Preregister paired diagnostics and twenty recording-workbench transfers"`, `git push --set-upstream origin codex/recording-video-path` | 0 each |
| Verify guest and staging | `D:\ReGain\.venv\Scripts\python.exe -B -m studio.guest check`, then guest `openssl dgst -sha256` for both staged executables and `pidin` | 0 each |
| Run B | `D:\ReGain\.venv\Scripts\python.exe -B runs/recording-video-path-observer/b.py B`. This collected the B sample and invoked the frozen fixture command below. | 0 |
| Frozen T34 fixture | `D:\ReGain\.venv\Scripts\python.exe -B evidence/final/20261204-diagnostics/t34.py pair final-t34-recording evidence/final/20261205-recording-video-path/B/t34-pair` | 0 |
| Run C | `D:\ReGain\.venv\Scripts\python.exe -B runs/recording-video-path-observer/c.py C`. It collected the C sample and invoked the same local observer once per slot, with arguments R01 through R20 in order. | 0 overall, 0 for each slot |
| Check close-out | Windows ReGain process inventory, loopback socket checks and QNX `pidin -F '%a %e %A'` | 0 |

The measurement observers live in the local ignored `runs/` directory. Their SHA-256 digests are in the [traceability receipt](traceability.json). The evidence includes the measured configuration, raw per-step decisions, events, stdout, stderr, exits and timing independently of the observer.
