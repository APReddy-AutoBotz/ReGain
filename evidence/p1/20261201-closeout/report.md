# P1 clean-clone verification

The clean-clone source was `codex/p1-hardening` at `7e3f5dbbe4050fa3cef6658e64f16bd8b6e2794c`. The clone came from the committed local Git repository with `--no-local --single-branch` and an empty destination. Its first `git status --porcelain` output was empty. The local QNX SDK and guest were already installed. [Reproduction procedure](../../../docs/p1-reproduction.md)

| Check | Result | Evidence |
|---|---|---|
| Fresh Python 3.12 environment, nine pinned Windows wheels, `pip check`, policy and guard builds | PASS, exit 0 for each | [Wheel hashes](rebuild.json) |
| QNX native and paced build scripts, pinned deployment with `--p1 --paced --diag`, and guest check | PASS, exit 0 for each. The clean production, paced and diagnostic builds matched every frozen SHA-256. The guest reported QNX 8.0.0. | [Build identities](rebuild.json) |
| `python -B -m unittest discover -v` | PASS, 71 tests, exit 0 | [Test output](host-regression.txt) |
| `regain.cmd --port 8784 --no-browser`, browser run and evidence downloads, `regain.cmd --port 8784 --stop` | PASS. The restricted C transfer completed 260 approvals and 1,040 steps. An invalid observation stopped a separate run at step 32. The stop-policy control produced nine ordinary approvals and 251 guard-owned approvals in the opt-in run, which completed all 1,040 steps. | [Export readback](browser-readback.json) · [Normal run](full-run.zip) · [Invalid observation](fault-run.zip) · [Policy stop](degraded-run.zip) · [Selected G3 comparison](comparison-export.json.gz) |
| `python -B -m studio.check_launcher --port 8785` | PASS, exit 0. Duplicate launch reused the active instance. Shutdown during a transfer succeeded, and restart returned an idle workbench. | [Launch receipts](launcher-check.json) |
| Independent readback of original G3 matched and paced evidence | PASS, exit 0 for each. Reintegrated 140,800 substeps and 130 final states, and recomputed 88 paced distributions. | [G3 physics](g3-offline.json) · [G3 timing](g3-paced-readback.json) |

The unchanged G5 file inventory exited 1 when it reached the interrupted phase-study gzip streams. The P1 inventory scanned every recoverable byte in those two digest-identified streams and applied the G5 checks to the candidate. Its public-source run exited 0 after the commit became available on GitHub. It inspected 619 tracked files, 664 objects including archive contents and 428 relative links. The selected restricted-path, binary-signature and token checks reported zero findings. The nine pinned wheels and public model sources were verified. The interrupted study retains its failed verdict. [Inventory](inventory.json) · [Interrupted streams](p1-partial-archives.json) · [Public comparison](public.json) · [Wheel provenance](wheels.json)
