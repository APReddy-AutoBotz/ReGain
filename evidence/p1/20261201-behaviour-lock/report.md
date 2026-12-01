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

T22 **FAIL** for both baseline attempts at `6fb6119`. The first retained 28,279 approvals and completed eight conditioning and 93 scored command sequences. The second retained 33,872 approvals, ten complete conditioning sequences and 114 complete scored sequences. All recovered approvals matched the corresponding G3 command bits. Neither attempt provided the complete 35,200 approvals in a single run. Native independent reintegration was **NOT RUN** for these incomplete matrices. [First inventory and raw file digests](matched-01/partial-inventory.json) · [Second inventory and raw file digests](matched-02/partial-inventory.json)

Both original study commands exited 1. Host deadlines stopped individual transfers, and the old JSON recorder also raised an exception on a NumPy Boolean while serializing the incomplete study summary. The per-session data and host logs are retained. The recovery inventory describes the raw files available after exit. Subsequent checkpoint runs use `scripts/run-p1-checkpoint.py` to persist each closed session and convert NumPy scalars during JSON serialization. They preserve the original watchdogs and comparison criteria.

T22 baseline retry **PASS**. With the guest available and the repaired recorder, the default SSH stdio run at `6fb6119` exited 0. All 35,200 commands matched G3 bit for bit in a single new run. Independent replay reproduced 140,800 substeps and all 130 final states. The first two failed attempts remain available above. [Full comparison and readback](matched-03/equivalence.json) · [Execution receipt](matched-03/exit.json)
