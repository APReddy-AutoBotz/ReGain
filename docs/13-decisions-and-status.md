# Decisions and execution status

Initial baseline 2026-11-28 IST. Status reflects planning only. All technical gates NOT RUN. Owner review pending for provisional engineering choices.

| Decision | Status | Rationale / revisit trigger |
|---|---|---|
| D01 Working name ReGain | Selected | Owner named repository; legal/trademark availability not established |
| D02 Robotics & Medical / QNX-specific bonus | Proposed | Rules allow QNX native target in QEMU; actual judging at sponsor discretion |
| D03 Simulation-only | Fixed for hackathon | No hardware purchase, human testing or clinical claims |
| D04 QNX controller + host MuJoCo | Proposed | Native QNX core, simpler host physics; confirm G0 |
| D05 x86_64 QEMU on supported Ubuntu | Proposed | Official QSTI supports Ubuntu 22.04/24.04; host route not yet validated |
| D06 Left virtual powered ankle, reduced planar model | Provisional | Scope control; independent of actual patient configuration; revisit if G1 fails |
| D07 Single supported transfer P0; multistep P1 | Proposed | Feasibility; disclose all support constraints |
| D08 Three matched baselines/policies and independent supervisor | Proposed | Empirical comparison and failure containment |
| D09 100 Hz initial experimental period | Provisional | Measure in G0/G3; not medical parameter or hard timing guarantee |
| D10 MIT for original project materials | Selected for hackathon baseline | Public open-source requirement; owner may review before release; third-party rights unchanged |
| D11 Direct main bootstrap, future milestone PRs | Selected | Repository empty; avoid overwrites; later review |
| D12 Local tools/no AI API costs | Proposed | Existing Codex and free noncommercial resources; ask owner for additional spend |

## Gate status
| Gate | Status | Evidence | Blocker |
|---|---|---|---|
| G0 | NOT RUN | None | License/host/target access and environment not confirmed |
| G1 | NOT RUN | None | G0; model not yet selected or validated |
| G2 | NOT RUN | None | G1 |
| G3 | NOT RUN | None | G2 |
| G4 | NOT RUN | None | G3 |
| G5 | NOT RUN | None | Prior gates |
| G6 | NOT RUN | None | Submission not made |

## Open questions
- Actual host virtualization, memory and disk availability, QNX license and QSTI setup.
- Which model and support constraints produce credible single transfer with fixed biological driver?
- What timing budget and predeclared comparison acceptance thresholds are supported by baseline variability?
- Which native scheduling/trace privileges are available on QEMU target?
- Whether project name can be used commercially; no patent search or clinical expert review complete.

## Update template
Date/time IST; author; branch/SHA; decision or milestone; observed commands/exit codes; evidence link/path; requirements and test IDs; status; blockers and alternatives; owner review; next gate. Do not erase previous failed results. Keep decisions and status consistent with actual repository changes.
