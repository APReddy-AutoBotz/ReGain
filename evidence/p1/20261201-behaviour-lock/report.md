# T22 baseline checkpoint

Branch `codex/p1-hardening` started from merged main `23b93d7e6775230b5f2864b6f490a1207d2b96a3`. Item 0 rebuilds the original native sources. The release-equivalence tooling is host-side.

| Check | Command | Exit | Result |
|---|---|---:|---|
| Native build | In Ubuntu with the installed SDP environment, `sh scripts/build-qnx.sh && sh scripts/build-qnx-paced.sh` | 0 | PASS. Both rebuilt x86-64 ELF hashes match G3. |
| Candidate freeze | `python -B scripts/freeze-p1.py` | 0 | PASS. [Measured binary and source digests](../../../experiments/p1-runtime-v1.json) |
| Host libraries and regression | `python -B -m controller.core.build_policy policy`, then `guard`, then `python -B -m unittest discover -v` | 0 each | PASS. 67 tests in 36.247 seconds with the installed Windows NDK and G5 Python environment. |
| Reference inventory | `experiments.release_equivalence.commands(G3)` | 0 | PASS. Validated artifact hashes and 35,200 approvals across 130 original native sessions. |
| Native sign-in preflight | `wsl -d Ubuntu --cd /mnt/f/ReGain -- python3 -B -m studio.guest check` | 1 | Existing guest session unavailable. |

With owner approval the existing four-vCPU overlay was started with restricted networking and loopback forwards 45222 (SSH) and 45223 (P1 data). The SSH public fingerprint matched the existing owner-verified pin. Project guest sign-in is required to deploy and measure.

T22 live comparison and candidate reintegration are pending a fresh native capture. Run `python -B -m experiments.matched_native NEW_DIRECTORY --freeze experiments/p1-runtime-v1.json`, then `python -B -m experiments.release_equivalence NEW_DIRECTORY`. Preserve each attempt in its own evidence directory.
