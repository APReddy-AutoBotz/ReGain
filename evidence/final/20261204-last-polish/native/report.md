# Last-polish native verification

Branch `codex/last-polish` started at `568e7c7abc048d0adaaa6693c1efa5978a81dcb8`. The existing local guest session passed `python3 -B -m studio.guest check` with exit 0 and reported QNX 8.0.0. The Windows host used Python 3.12.9, MuJoCo 3.3.7 and NumPy 2.5.5.

## Frozen executables

**PASS**, exit 0. Source checks `frozen_runtime(True)` and `verify_freeze()` accepted the frozen inputs. On the guest, `openssl dgst -sha256` matched both deployed production controllers to their respective one- and two-prosthesis freezes. [Controller digests and guest stdout](guest-digests.json)

## T26 SSH stdio, initial attempt

**FAIL**, exit 1 after 713.271 s. The first scored session received all 260 approvals and completed 1,040 substeps, then the transport exited 1. Its native stderr recorded role priorities and the first service decision. At scored session 65 the runner stopped at the host startup deadline before receiving READY, with zero observed cycles or advanced substeps for that session. Equivalence replay did not run on this incomplete matrix. [Termination record](t26-stdio/interruption.json) · [Execution error](t26-stdio/execution-error.json) · [First trial stderr](t26-stdio/native/g3-8b0e36cd1ba4-0-1-nominal-A.stderr.txt)

A three-second host sample taken after termination measured 83.1% CPU activity and 91% physical memory use, with 1.48 GB available. That later sample cannot establish the cause of either failure. [Host observation](host-observations.jsonl)

## T26 authenticated TCP

**PASS**, exit 0 after 679.492 s. The frozen controller matched all 35,200 original approved commands bit for bit in ten conditioning and 120 scored sessions. Independent host replay checked 35,200 observations, 140,800 substeps and 130 final states. [TCP result](t26-tcp/equivalence.json) · [TCP manifest](t26-tcp/manifest.json) · [Exact executable, command arguments, working directory, UTC times and exits](commands.jsonl)

## T26 SSH stdio, complete repeat

**PASS**, exit 0 after 1,361.099 s. A new full matrix matched all 35,200 original commands bit for bit. Independent replay verified 35,200 observations, 140,800 substeps, ten conditioning snapshots and 130 final states. There were zero stopped requests in either passing matrix. The TCP and SSH repeat manifests recorded checkout revisions `9cc25eb` and `706e4fb`, respectively. [SSH repeat receipt](t26-stdio-retry/equivalence.json) · [SSH repeat manifest](t26-stdio-retry/manifest.json)

A separate SHA-256 pass read all four serialized artifacts from disk for each completed matrix and matched all eight to their own manifest entries. The same check recorded the sizes and hashes of the available artifacts from the incomplete SSH run. The wall times include independent host replay. [Serialized artifact checksums](artifact-checksums.json) · [Commands and exits for all three attempts](commands.jsonl)

## Retained T34 receipt

**Checksum PASS**, exit 0. The guest receipt's original Git bytes, current Git bytes and working file all yielded SHA-256 `123e1c661562e7212d55e68fdca58ad70e1e3ee708cb2909279e0efe4b962219`. The original paired T34 reported both legs ACTIVE at cycle 8 and STALE after supervisor loss, with an age of 1,614,849,578 ns for each leg. This checkpoint verified the preserved original result. [Checksum receipt](t34-checksums.json) · [Original native observations](../../20261204-diagnostics/t34-pair/results.json)

The check hashed each artifact as returned by `git cat-file blob eda336d:<path>` and `git cat-file blob HEAD:<path>`. For the original native stderr log it also compared `git hash-object --path=<path> <path>` with the original Git object to account for Windows checkout line endings.

## Fresh T34 preflight

The guest's existing paired reader (PID 9568289) was bound to the prior session `final-t34-pair`. Both 88-byte supervisor pages remained after the prior loss. A read returned `session=final-t34-pair state=STALE left_age_ns=28452325336680 right_age_ns=28452325336680`. A new diagnostic session needs a reader registered to a fresh name because the frozen writer creates its pages exclusively. This read checks the retained state only.

The owner registered the verified reader to `final-t34-lastpolish` (PID 16998430). The first new T34 fixture **failed**, exit 1. It applied eight approved command pairs and 32 substeps, but the first device read already had an age of 601,701,657 ns, beyond the 500 ms freshness limit. The fixture stopped before sending SIGKILL. Its normal shutdown removed both test pages and left the owner-registered reader available. [First T34 attempt](t34-pair/results.json)

```powershell
D:\ReGain\.venv\Scripts\python.exe -B evidence/final/20261204-diagnostics/t34.py pair final-t34-lastpolish evidence/final/20261204-last-polish/native/t34-pair
```

## Fresh T34 supervisor-loss test

**PASS** on the complete repeat, exit 0. After the browser and host checks exited, the same frozen fixture read `ACTIVE` on both ankles at sequence 8. It verified its own disposable supervisor PID 17117216 and sent SIGKILL (exit 0). The second device read returned `session=final-t34-lastpolish state=STALE left_age_ns=2319438970 right_age_ns=2319438970`. [Fresh and stale reads](t34-pair-retry/results.json)

```powershell
D:\ReGain\.venv\Scripts\python.exe -B evidence/final/20261204-diagnostics/t34.py pair final-t34-lastpolish evidence/final/20261204-last-polish/native/t34-pair-retry
```
