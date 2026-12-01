# Four-substep host physics profile

On identical recorded inputs in one process, caching the posture driver's live views and replacing scalar clipping reduced its median from 0.597 to 0.086 ms. The uninstrumented four-substep callback fell from 1.555 to 0.996 ms at the median and from 2.577 to 1.540 ms at p99. The main measured cost in the old driver was Python-side access and clipping. The cause of the entire historical 1.93-to-3.30 ms shift could not be identified within the study limit. [Paired measurements](paired.json) · [Measurement script](compare-drivers.py)

The first paced study recorded a 1.93 ms median for four substeps during idle trials. The P1 TCP study recorded 3.30 ms at the median and 5.84 ms at p99. Both recorded only the total callback time. The historical records cannot separate Python execution, solver work and host scheduling delay within that interval. [G3 study](../../g3/20261129-native/paced/report.md) · [P1 TCP study](../../p1/20261201-tcp/paced-01/report.md)

The callback starts after the host validates the native decision. It applies the command, advances four MuJoCo substeps, measures support and forces, and checks each substep for abort conditions. Both observation builds fall outside that interval. JSON and gzip recording runs after the timeline. The callback timestamps and increments its step count. [Paced callback](../../../experiments/paced_native.py)

The host-only profile replayed the 259 actual approvals from P1 TCP trial 1. It compared observations before and after each group of four substeps. In the first detailed baseline pass, the posture driver took 0.455 ms at the median, compared with 0.062 ms for `mj_step`, 0.046 ms for `mj_forward`, 0.291 ms for safety measurements and 0.111 ms for abort checks. Observation building took another 0.067 ms before and 0.074 ms after the callback. Timed wrappers add overhead. [Original measurements](before.json) · [Replay procedure](../../../experiments/profile_host_physics.py)

Four named MuJoCo lookups took 11.93 µs per iteration at the median across five batches of 10,000 iterations. Reusing the same live views took 0.44 µs. Bounding one scalar took 7.16 µs with NumPy and 0.10 µs with comparisons. The revised driver caches the live joint and actuator views and bounds scalars directly. The original G3 command readback reproduced 35,200 observations, 140,800 substeps and 130 final states. [Microbenchmarks](microbench.json) · [G3 readback](g3-readback.json)

Sequential whole-process profiles were highly sensitive to host conditions. Uninstrumented median times measured 0.938 and 0.967 ms in the initial process and 6.068 and 7.103 ms in the later process. The unchanged safety measurements and solver also slowed. The Windows thread CPU clock advanced in 15.625 ms increments, too coarse to attribute an individual millisecond-scale pause. [Original profile](before.json) · [Later profile](after.json)

The paired comparison alternated old and revised driver methods in one process. Each cell pools 518 measured four-substep cycles from two full replays. Detailed rows time their named operations. The inclusive step row includes the driver and MuJoCo calls. All eight replays ended at the same full simulator-state digest.

| Stage, ms | P1 median | P1 p99 | P1.1 median | P1.1 p99 |
|---|---:|---:|---:|---:|
| Four-substep callback without timing wrappers | 1.555 | 2.577 | 0.996 | 1.540 |
| Driver | 0.597 | 1.114 | 0.086 | 0.211 |
| MuJoCo step | 0.083 | 0.227 | 0.078 | 0.198 |
| MuJoCo forward | 0.062 | 0.114 | 0.060 | 0.154 |
| Four plant steps, inclusive | 0.758 | 1.465 | 0.233 | 0.537 |
| Safety measurements | 0.377 | 0.879 | 0.364 | 1.159 |
| Abort checks | 0.150 | 0.278 | 0.143 | 0.311 |
| Observation before callback | 0.087 | 0.185 | 0.090 | 0.293 |
| Observation after callback | 0.095 | 0.287 | 0.096 | 0.305 |

Four unscored native sessions used SSH, TCP, TCP and SSH in that order on each revision, without a burner. Before the change, callback medians were 2.303, 2.606, 3.019 and 2.614 ms. After the change, they were 0.782, 0.687, 0.985 and 1.252 ms. All eight sessions qualified. The transport ranges overlapped, and the verified native reply had already arrived when each callback started. These measurements cannot isolate host or guest contention in the earlier historical runs. [Original sessions and sample counts](live-before/comparison.json) · [Revised sessions and sample counts](live-after/comparison.json) · [Fresh native equivalence](../20261201-t22/report.md)

From the project checkout, run `python -B -m experiments.profile_host_physics NEW_OUTPUT.json` for the separate profile and `python -B evidence/p1-1/20261201-host-physics/compare-drivers.py ORIGINAL_P1_CHECKOUT NEW_PAIRED.json` for the paired profile. For live comparisons, run `python -B PATH_TO_FOLLOWUP/scripts/profile-paced-transports.py NEW_DIRECTORY` from each retained checkout. Both live comparisons and the paired profile exited 0.
