# NOT-ADOPTED

**T36 failed on December 5, 2026, before the December 9, 20:00 IST cutoff.** Each of the three policy children successfully raised its own FIFO priority from 8 to 9. Each call returned 0 with errno 0, and an immediate scheduler readback returned 9. The probes restored priority 8 before forwarding the original proposal. An inability to raise priority was required for adoption. [Single policy receipt](one-t36.json) · [Left and right policy receipts](two-t36.json)

The tested branch was `codex/least-privilege` at `a84e314`, with controller implementation `c9b32a5` and main base `02236d9`. The guest was QNX 8.0.0 x86pc. The failure stopped adoption. Main and the release workbench retain their frozen executables. The exploratory branch is retained for review.

## Running-process evidence

While each launcher was waiting for input after READY, `pidin` reported the real, effective and saved UIDs as **1000 / 1000 / 1000** in both the frozen and candidate workers. In the one hardened worker and both paired hardened workers, all **86 named entries** and **`eol`** read `--L-`. The absent R and N flags denote denial in the root and non-root domains respectively. L denotes the lock. The end-of-list entry covers future unnamed abilities. The supervisor and ingress tables matched the frozen controls. [Single baseline](one-baseline-pidin.txt) · [Single candidate](one-candidate-pidin.txt) · [Paired baseline](two-baseline-pidin.txt) · [Paired candidate](two-candidate-pidin.txt) · [QNX pidin flag definitions](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/p/pidin.html)

## T36 results

Each worker ran the calls during its second proposal. Its PID in stderr matched the live priority-8 child in the independent process snapshot. All three workers produced the following results. Both launchers exited 0, with all four decisions and command values matching their frozen controls apart from the guest measurement timestamps. These four observations were replayed from the existing native transfer capture. [Single test process table](one-t36-pidin.txt) · [Paired test process table](two-t36-pidin.txt) · [Test-only probe](probe.cpp)

| Operation | Return | errno | Verdict |
| --- | ---: | --- | --- |
| Fork a child | −1 | 1, EPERM | PASS |
| Raise own FIFO priority from 8 to 9 | 0 | 0 | **FAIL** |
| Raise own FIFO priority from 8 to 64 | −1 | 1, EPERM | Denial confirmed |
| Open the registered status device with O_WRONLY | −1 | 30, EROFS | PASS |
| Attach a fresh pathname with resmgr_attach | −1 | 1, EPERM | PASS |
| Map one physical page read-only using MAP_PHYS | MAP_FAILED (−1) | 1, EPERM | PASS |

QNX permits an unprivileged thread to change priority within its configured unprivileged range. The denial at 64 therefore coexists with the observed increase to 9. The status endpoint was the actual frozen paired diagnostic manager. Its open handler returns EROFS for a write open. The pathname probe used an existing private channel, and the memory probe never accessed the requested page. [QNX priority ranges](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.prog/topic/overview_Priority_range.html) · [Registered device receipt](status-device.json) · [Write-open handler](../../../controller/qnx/regain_pair_diag.cpp)

## Remaining gates

| Requested item | Disposition |
| --- | --- |
| Both UID domains, end-of-list default and UID retention | PASS |
| T36 prohibited operations with continued approved proposals | FAIL |
| Full-length T26 over SSH | NOT RUN |
| Full-length T26 over TCP | NOT RUN |
| Paired SSH workbench block, 10 normal and 10 left-policy-stop slots | NOT RUN, 0/20 attempted |
| Paced timing, descendant pinning and frozen-baseline comparison | NOT RUN |
| Release promotion, README row, docs/07, traceability and gate ledger | NOT ADOPTED. The prerequisite gate failed. |

No README row was added. This run supplies no new full-length T26 equivalence or timing result.

## Commands and evidence

1. Built both test executables in the licensed SDK with `sh evidence/least-privilege/20261205-t36/build-test.sh` (exit 0). The linker wraps the existing proposal entry point only in the test binaries. Each wrapper forwards the original arguments and result. [Build commands and compiler flags](build-test.sh)
2. Compared the guest SHA-256 before each session. The one-ankle test build was `f3793e567b06dfc3d674b171f97463996a709a4d66c6a8e12de0f5ef892b8593`. The paired test build was `ddc800a9926ddd3514e557c52f22c3a7b7ff794e774adf699aa20eec28e9aaa2`. The distinct frozen and uninstrumented candidate hashes are recorded with the original gate. [Artifact digests](../20261205/native-readback.json)
3. For each frozen, candidate and instrumented launcher, ran `inspect-session.sh` as `qnxuser` in a fresh guest directory, passing the executable and the arguments saved in its JSON receipt. The input contained the first four observations from the stage-D paired capture, encoded with the checked-in observation protocol. Each guest session exited 0. The script reads UID and ability data before releasing input. [Guest inspection commands](inspect-session.sh) · [One-ankle control run](one-baseline.json) · [Paired control run](two-baseline.json)
4. Ran `python3 -B evidence/least-privilege/20261205-t36/verify.py` against the saved captures. It exited **1** on the three successful priority increases. [Readback verifier](verify.py)
