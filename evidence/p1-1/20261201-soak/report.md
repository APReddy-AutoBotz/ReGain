# Workbench reliability soak

**120 of 120 fresh workbench sessions completed**, with 124,800 approved MuJoCo substeps and zero unapproved substeps. Each session used the restricted C transfer, zero velocity offset and normal display pacing. Native sessions ran consecutively on the same prepared QNX 8.0.0 guest between 13:01 and 13:44 UTC on December 1. Every scheduled run has a receipt and its own session ID. [Outcome ledger](soak-01/sessions.jsonl) · [Independent receipt readback](readback.json)

| Block | Runs | Successes | Sign-in | Before READY | Host deadline | Guest error | Transport error | Physics abort | Other |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A · TCP | 50 | 50 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| B · SSH stdio | 50 | 50 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| C · TCP, policy killed | 20 | 20 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

A and B each received 260 ordinary approvals per run. In C the operator fixture enabled degraded operation with a 50 ms policy budget before launch. Each native controller acknowledged the kill before observation 41. Each run recorded 40 ordinary approvals followed by 220 fresh guard-owned degraded approvals and ended with channel exit 0. [Block counts](soak-01/summary.json) · [Example C receipt](soak-01/C-01/result.json)

The workbench clears its wake event when it consumes the policy-kill request. This preserves display pacing through the remaining degraded intervals. No failure class triggered the protocol's repair and repeat rule. The outcome is limited to these 120 transfers on this prepared guest. The earlier P1 interruptions and the separately exercised expired-sign-in recovery remain documented. [Earlier failures and sign-in](operating-conditions.md)

On the runtime frozen at `75d6b13`, `python -B -m experiments.soak_native evidence/p1-1/20261201-soak/soak-01` exited 0. Independent readback checked the prescribed order, unique session identities, bound READY and fault acknowledgements, approval counts, final steps, channel exits and non-overlapping session times. [Preregistered protocol](../../../experiments/soak-protocol.md) · [Native equivalence](../20261201-t22/report.md)
