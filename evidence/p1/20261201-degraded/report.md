# T18 policy loss and budget faults

The protocol was fixed at `3983be2`. The final seven-case run passed. `python -B -m experiments.degraded_native evidence/p1/20261201-degraded/trials-03` exited 0. All 71 host tests passed. [Final case metrics](trials-03/summary.json) · [Predeclared protocol](../../../experiments/degraded-protocol.md)

| Restricted transfer | Completed | Peak right resultant (N) | Peak horizontal support (N) | Peak absolute pitch (rad) |
|---|---|---:|---:|---:|
| Kill at cycle 41, both repeats | Yes | 269.593 | 19.014 | 0.06314 |
| Hang at cycle 41, both repeats | Yes | 269.593 | 19.014 | 0.06314 |
| Restart policy after kill | Yes | 269.593 | 19.014 | 0.06314 |
| Invalid pitch at cycle 71 while degraded | No | 269.313 | 3.374 | 0.01174 |
| Kill with fallback disabled | No | 231.100 | 3.374 | 0.01174 |
| G3 passive reference | Yes | 270.244 | 18.627 | 0.06335 |

The two stopped transfers have partial force windows of 121 samples and one sample respectively. In completed fault runs, the guard approved the ramp from cycle 41 and held zero thereafter. Restarting the policy could not restore ACTIVE. The inactive policy branch, invalid input and host step gate were tested separately. These are simulated outcomes.

The first run passed. A subsequent run failed before READY in one hang trial and hit the host deadline at cycle 225 in one kill trial. The final repeat retained the same physical parameters, budget and fault cycles. Default-off host decoding was corrected to reject a degraded status before delivery to the independent gate. [Initial trials](trials-01/summary.json) · [Failed trials](trials-02/summary.json)

T22 **PASS** with degraded mode off at `7bf0fbb`. The default SSH transport completed all 130 sessions. All 35,200 approved commands matched G3 exactly, and independent replay reproduced 140,800 physics substeps and 130 final states. The checkpoint command exited 0. [Command comparison and reintegration](matched-01/equivalence.json) · [Execution receipt](matched-01/exit.json)
