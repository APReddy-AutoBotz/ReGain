# P1.1 follow-up checkpoint · December 1, 2026

The `codex/p1-1-followup` branch started from `e5cf0f95b7a8b7a45512972263dd5986a6b0565a` after PR #7 merged. Timing and soak rules were committed at `c998ede1b324bf1e07979790825b84be9496dfb9`. The measured host and guest sources were frozen at `75d6b138df56733869316bf323c9f5e305489afe`. Subsequent commits record measurements and documentation. [Runtime freeze](../../../experiments/p1-1-runtime-v1.json) · [Reproduction instructions](../../../docs/p1-reproduction.md)

| Check | Verdict | Observed result |
|---|---|---|
| Four-substep host profile | PASS on equivalence | Paired median callback decreased from 1.555 to 0.996 ms. The historical transport-to-transport shift remains unattributed. [Profiles, commands and limitations](../20261201-host-physics/report.md) |
| Host regression | PASS | The policy and guard test libraries rebuilt. All 71 tests passed, exit 0. [Test output](host-regression.txt) |
| T22, TCP and SSH stdio | PASS / PASS | Each transport matched 35,200 command bit patterns and reintegrated 140,800 substeps, exit 0 for both. [Matrix receipts and build commands](../20261201-t22/report.md) |
| T25, priority-7 load | PASS | Guest service p99 0.867 ms against 0.376 ms idle, ratio 2.31. All nine sessions qualified, three per load level. [Timing and readback](../20261201-preemption/report.md) |
| NFR-02, all 10 ms releases on time | FAIL in each condition | On time per 780 scheduled releases: 779 idle, 774 below policy priority, 742 at policy priority. [Stage timings and sample counts](../20261201-preemption/paced-01/report.md) |
| Workbench soak | PASS | TCP 50/50, SSH stdio 50/50, TCP with policy kill 20/20. Zero unapproved steps. [Receipts, failure classes and command](../20261201-soak/report.md) |
| Expired-sign-in feedback and recovery | PASS | The workbench reported the unavailable session and subsequently verified the running guest and controller digest after the owner signed in. [Workbench responses](../20261201-soak/operating-conditions.md) |

All experiments concern one simulated prosthetic ankle and one virtual target. The original G3 combined criterion for controller C versus A and C-ablation failed in both envelopes. The next checkpoint is owner review of P1.1. The two-prosthesis preview starts from the merged follow-up. [G3 comparison](../../g3/20261129-native/matched/report.md)
