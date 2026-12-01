# T24 policy phase

The QNX-local ABI is version 2. The supervisor transports the policy's phase after computing the guard decision. The workbench reads the phase and its source from the returned decision. The original observation schema and the physical contact-derived phase display are unchanged.

`python -B -m experiments.phase_replay evidence/p1/20261201-phase/t24-01.json` exited 0. All 260 native phases matched the Windows portable policy for repeat 1 of the restricted, zero-offset C trajectory. All reported the policy as source. This was observation replay, with zero physics steps. [Per-cycle results](t24-01.json)

Both QNX build scripts, digest-verified deployment and all 67 Windows host regression tests exited 0. The production SHA-256 was `c4a15048189a040c982452e037b8ae253d7a2a5e006931a5ff362bf9a2883228`. The instrumented SHA-256 was `15604a99aa52877c4c30acb5384c3d61834996595f02f4791dabb5d74e06e005`. The full T22 matrix is tracked separately.
