# T24 policy phase

The QNX-local ABI is version 2. The supervisor transports the policy's phase after computing the guard decision. The workbench reads the phase and its source from the returned decision. The original observation schema and the physical contact-derived phase display are unchanged.

`python -B -m experiments.phase_replay evidence/p1/20261201-phase/t24-01.json` exited 0. All 260 native phases matched the Windows portable policy for repeat 1 of the restricted, zero-offset C trajectory. All reported the policy as source. This was observation replay, with zero physics steps. [Per-cycle results](t24-01.json)

Both QNX build scripts, digest-verified deployment and all 67 Windows host regression tests exited 0. The production SHA-256 was `c4a15048189a040c982452e037b8ae253d7a2a5e006931a5ff362bf9a2883228`. The instrumented SHA-256 was `15604a99aa52877c4c30acb5384c3d61834996595f02f4791dabb5d74e06e005`. The full T22 matrix is tracked separately.

The live workbench also completed 1,040 solver steps and displayed four distinct native phase values with the source `policy`. The first T22 matrix was interrupted after 12,778 recoverable approvals and has incomplete gzip streams. Each recovered command bit pattern matched G3. [Workbench readback](workbench.json) · [Interrupted matrix inventory](matched-01/partial-inventory.json)

T22 and T24 **PASS** for the retained phase revision `9ddf080`. The second default-transport matrix completed all 130 native sessions and 35,200 approvals. Every command bit matched G3, and offline reintegration verified 140,800 substeps and all 130 final states. The checkpoint command exited 0. [Command comparison and reintegration](matched-02/equivalence.json) · [Execution receipt](matched-02/exit.json)
