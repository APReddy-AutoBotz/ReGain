# T19 diagnostics checkpoint

The supervisor publishes a fixed-size snapshot of delivered decisions using lock-free 64-bit atomics. Each read-only manager is bound to one named simulation session. Its reader takes at most four attempts to obtain a consistent snapshot. A reader can return EAGAIN during an update. Opening the shared object and formatting text occur in the diagnostic process.

QNX production, instrumented, diagnostic and bounds-fixture builds exited 0. Digest-pinned deployment exited 0. All 71 Windows regression tests passed. Production SHA-256 is `07c136002c6a189b9b740c26097e3e30d0a98a8f21c1fe10d06335fbaaf8d550`.

The `qnxuser` registration probe returned exit 1 with `resmgr_attach /dev/regain/status: Operation not permitted`. The final manager drops to `qnxuser` immediately after the owner-authorized root registration. [First probe](registration-01.json) · [Final binary and probe](registration-02.json)

T19 live acceptance requires the owner-started manager. The test command is `python -B -m experiments.diagnostics_native --diag-pid PID OUTPUT.json`. It checks a same-sequence snapshot, access refusals, effective priority during repeated reads, loss of the manager, and all 260 command bit patterns and the final state of the restricted C reference cell.
