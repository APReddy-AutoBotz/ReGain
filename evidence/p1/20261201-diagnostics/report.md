# T19 diagnostics checkpoint

The supervisor publishes a fixed-size snapshot of delivered decisions using lock-free 64-bit atomics. Each read-only manager is bound to one named simulation session. Its reader takes at most four attempts to obtain a consistent snapshot. A reader can return EAGAIN during an update. Opening the shared object and formatting text occur in the diagnostic process.

QNX production, instrumented, diagnostic and bounds-fixture builds exited 0. Digest-pinned deployment exited 0. All 71 Windows regression tests passed. Production SHA-256 is `07c136002c6a189b9b740c26097e3e30d0a98a8f21c1fe10d06335fbaaf8d550`.

The `qnxuser` registration probe returned exit 1 with `resmgr_attach /dev/regain/status: Operation not permitted`. The final manager drops to `qnxuser` immediately after the owner-authorized root registration. [First probe](registration-01.json) · [Final binary and probe](registration-02.json)

T19 **PASS** on `acbe3c5`. The owner registered the manager from the guest console. It reported PID 921629 and UID 1000 after dropping privileges. `python -B -m experiments.diagnostics_native --diag-pid 921629 evidence/p1/20261201-diagnostics/t19-01.json` exited 0. The sequence-20 snapshot and 39 concurrent reads matched the host decision timestamps and counters. Assigned and effective priority stayed at 10. Write, truncate and devctl were refused, and the snapshot stayed unchanged. The endpoint disappeared when the fixture stopped the manager at sequence 170. All 260 commands matched G3 bit for bit, and the final solver state matched after 1,040 steps. [Live receipts](t19-01.json)

T22 **PASS** on the same retained revision with the default configuration. All 35,200 approved commands matched G3 across 130 sessions. Independent replay verified 140,800 substeps and all final states. The checkpoint command exited 0. [Full comparison](matched-01/equivalence.json) · [Execution receipt](matched-01/exit.json)
