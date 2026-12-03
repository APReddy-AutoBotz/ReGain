# Stage C four-arm host study

**Study execution PASS, combined mechanical criterion FAIL.** All 80 host-only transfers completed. All matched initial states and repeat outcomes agreed. X2 lowered the peak resultant on the initially loaded foot in both directions. RMS horizontal support increased in every comparison against L2 and X2-ablation. The combined criterion failed in all 40 pairs. [Per-arm outcomes and signed trade-offs](matched-results.md)

**Offline reintegration PASS.** Replaying the two original approved commands reproduced 20,800 observations and command pairs, 83,200 solver steps and 80 final integration states. The first readback exited 1 because the CSV reader treated boolean contact flags as floats. The corrected reader compared the stored booleans directly and exited 0 on the same raw files. [First reader output](host-reintegration.log) / [Verified replay](matched/reintegration.json) / [Immutable host baseline](../../../experiments/two-host-v1.json)

**T26 PASS.** SSH and TCP separately reproduced 35,200 one-ankle G3 commands and 140,800 physics substeps with 130 matching final states. All 76 host regression tests passed. [SSH receipt](t26-stdio/equivalence.json) / [TCP receipt](t26-tcp/equivalence.json) / [Host output](host-regression.log)

Branch `codex/v2-two-prosthesis`. [Measurement revision and host conditions](matched/manifest.json) / [Command exits and timestamps](commands.jsonl). Stage D uses the frozen host trajectories in the two-policy QNX comparison. The preview remains limited to the supported planar model.
