# T22 release equivalence

**PASS on both transports.** The first full TCP and SSH stdio matrices each reproduced all 35,200 original G3 command bit patterns. Each independently reintegrated 140,800 solver steps, checked 35,200 observations and 130 final states, and recorded zero stopped requests. Each matrix used 10 fresh conditioning sessions and 120 fresh scored transfers. The matrices overlapped on the same virtual guest using separate controller processes. The timing and soak sessions ran separately. [TCP manifest](tcp-01/manifest.json) · [SSH stdio manifest](stdio-01/manifest.json)

| Command from the P1.1 checkout | Exit | Receipt |
|---|---:|---|
| `python -B scripts/run-p1-checkpoint.py evidence/p1-1/20261201-t22/tcp-01 --transport tcp` | 0 | [TCP command comparison and independent readback](tcp-01/equivalence.json) |
| `python -B scripts/run-p1-checkpoint.py evidence/p1-1/20261201-t22/stdio-01 --transport stdio` | 0 | [SSH stdio command comparison and independent readback](stdio-01/equivalence.json) |
| `python -B -m unittest discover -v` after rebuilding both Windows test libraries | 0 | [All 71 host tests](../20261201-closeout/host-regression.txt) |

The measurement revision was `75d6b138df56733869316bf323c9f5e305489afe` on `codex/p1-1-followup`. The production and diagnostic ELFs matched P1. The separately linked timing ELF changed to support priorities 7 and 8. The installed QNX toolchain built both targets with `sh scripts/build-qnx.sh` and `sh scripts/build-qnx-paced.sh` (both exit 0). On the signed-in guest, `python3 -B scripts/deploy-frozen-controllers.py --p1-1 --paced --diag` verified the two existing digest-named programs and installed the new timing program (exit 0). [Source and executable pins](../../../experiments/p1-1-runtime-v1.json)
