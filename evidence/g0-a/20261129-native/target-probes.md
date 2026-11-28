# QNX guest measurements • November 29, 2026 IST

The authenticated QSTI guest reported `QNX 8.0.0 x86pc`. The host clock recorded November 28 UTC. At evidence review, the checkout was on `codex/g2-integration` at `051423718a5375c897a816b1bb4533fa5eb12030` with local changes. The cross-build transcript and guest-verified SHA-256 values identify the deployed binaries. [Build transcript](../20261128-wsl-qemu/serial-build.txt) · [Five deployment receipts](deploy-184023.txt)

| Check | Result | Guest observation |
|---|---|---|
| Native hello | PASS | The deployed ELF printed the guest OS, release and machine. Exit 0. |
| T01 cross-process IPC | PASS | The first send returned 43 in 28,759,687 ns. With a 250,000,000 ns budget, the withheld reply timed out in 250,989,366 ns, the send in 250,615,977 ns and an empty receive in 251,137,143 ns. All three returned guest errno 260. |
| T01 scheduling snapshot | PASS | The client obtained FIFO priority 9. The receiving server reported effective priority 10 before receive and 9 after receive. |
| Supervisor with approval, hang, stale proposal, cancellation, disconnect and unblock | PASS | The launcher returned 0 for all six cases on both runs. |
| Original supervisor default-priority trial | FAIL | The dispatch snapshot reported sender 9, assigned 9 and effective 9. The original probe also required the assigned value to equal the launch level of 10. Its terminal result was FAIL, exit 1 on both runs. |
| Original supervisor fixed-priority trial | PASS | The dispatch snapshot reported sender 9, assigned 10 and effective 10. Exit 0 on both runs. |
| T14 short trace | BLOCKED | The ordinary guest user invoked `tracelogger -s 2 -S 1M`. It returned 255 with “Operation not permitted.” The concurrent IPC probe exited 0. The guest shell could not find `traceprinter`. |

The command transcripts contain each observed exit code. During forked probes, concurrent guest processes interleaved characters on stdout, including when their output was redirected to a private regular file. The original text is preserved. The summary uses complete measurement records, unambiguous terminal result lines and shell-observed exit values. Timing values describe the individual samples on this VM. [Direct guest commands](guest-probes-184302.txt) · [Regular-file repeat](guest-probes-184352.txt)

The first raw ELF upload stopped at host offset 2048 in the initial file and returned 1. The successful upload sent printable base64 through length-bounded `dd` reads in raw terminal mode, with 512-byte block acknowledgements, 8-byte writes and a 1500-byte/s send rate. The guest independently decoded and checked each binary's byte count and SHA-256 before atomic publication. [Failed attempt](deploy-183854.txt) · [Complete upload](deploy-184023.txt)

Reproduce the guest commands from the direct transcript using the five verified binaries under `/tmp/regain-20261128`. The paired replay and MuJoCo evidence are tracked independently. The corrected comparator was deployed separately through an owner-authenticated loopback SSH session. Both corrected trials exited 0. At dispatch, policy acknowledgement and retained ingress, the inherited channel reported effective priorities 9, 8 and 8. The fixed channel reported 10, 10 and 10. The record includes the source digest, ELF digest, byte count and individually written process measurements. [Corrected probe receipts and trials](priority-corrected-185548.txt) · [Host-only serial adapter tests](host-serial-tests.txt)