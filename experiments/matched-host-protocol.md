# Portable matched-controller comparison

**HOST-ONLY, lockstep.** This experiment checks whether the six portable simulation policies can be run under identical conditions and characterizes their mechanical effects. The native QNX controller, independent processes, IPC behavior and scheduling require a separate G3 evaluation on a licensed target.

## Population and assignment

The plant is the frozen free-pitch Walker. Every trial uses the same torso and ankle mechanics, motor gear, limits, right-side driver, unsupported vertical translation and horizontal spring-damper. Starting from the accepted right-dominant pose, add one of five horizontal root velocities (−0.025, −0.0125, 0, +0.0125, +0.025 m/s). Each independently conditioned case is restored into a fresh simulation for every arm and profile. The full MuJoCo integration-state hash must match across that block. Repeat all conditions independently twice. The five variations are deterministic perturbations. Repeats assess numerical reproducibility.

The nominal and restricted profiles set the synthetic right normal-force envelope to 1.0 or 0.8 times model weight. The thresholds are engineering choices. Both profiles use exactly the same motor capabilities, driver gains, ankle mechanics and desired posture. A mechanical restriction would require a separate model parameter intervention such as reduced available biological joint torque.

Each envelope uses A (local active), B (bounded mirroring), C (bilateral), C-ablation and a simple phase reference. Zero ankle input characterizes passive mechanics separately. The candidate and ablation share tuning; the independent supervisor always sees the complete observation. Gains and limits are fixed in source before testing and applied across all variations and profiles. No fitting on these trial outcomes is permitted. [Frozen matrix](matched-host-v1.json)

The ablation removes continuous right-foot normal and resultant load feedback and its exposure memory. Its remaining categorical phase estimate is derived from measured contacts. The phase reference uses the debounced contact phase and a fixed double-support command target. Common command limits are ±0.5 dimensionless Walker left-ankle control and 2 control units/s maximum slew.

## Control and measurement

Controls update every four 2.5 ms physics substeps. Each request starts with a measured v1 observation; its host-only approved command is held for at most that interval. The trial ends on a missing/late/invalid approval or an individual physics abort. The unscored conditioning sequence reproduces the accepted G1 zero-input procedure through the same host gate and passive candidate. Every conditioning approval is recorded separately, before the shared plant state is restored for the six arm policies. Record the precise terminal reason and all available pre-abort rows. The 1 s wall-clock watchdog allows lockstep host characterization; use separate paced trials to measure native deadlines. Envelope limits are configuration parameters and cannot change mid-trial.

Retain the G1 transfer trajectory, endpoint dwell checks, abort criteria and primary window (steps 160–480 inclusive, 0.4–1.2 s). The primary measure is peak right-foot resultant from the sum of world-frame ground-on-foot vectors. Also measure right normal peak, peak normal-force excess, duration and time integral of positive normal-force excess. Use the same right-endpoint quadrature as T15. Measure torso peak absolute pitch and pitch rate, minimum COM height, horizontal and vertical support force, pitch support moment, transfer completion, actual command total variation and peak slew. The first command change is relative to zero after conditioning. Log host observations, approvals, rejected requests, approved commands and every scored physics substep. A STOP cannot advance physics.

## Decision rules

Report each individual outcome and signed within-condition C-minus-baseline differences. Compare C with A, B, the phase reference and C-ablation separately. Report ranges across the five variations in each profile. Incomplete pairs retain their termination reasons and partial traces, and cannot support a beneficial contrast. The passive arm supplies a separate reference.

For each complete matched pair, flag an across-metric improvement only when all of the following apply.

- The C peak resultant drops by at least 2% of the plant's weight (the G1 engineering effect size).
- C's integrated normal-force excess does not increase beyond 1e−8 N·s, and excess duration increases by at most one physics step.
- The peak and RMS horizontal support, vertical force and pitch moment do not increase by more than 1e−8 in their respective units. Peak torso pitch rises by at most 0.05 rad and minimum COM height drops by at most 0.025 m (G1 limits).
- The approved command satisfies the common slew and amplitude bounds. Report total variation even when it increases.

A profile-wide effect against one baseline requires all ten matched contrasts to meet these criteria. This is a deterministic feasibility rule with no statistical independence assumed between repeat runs. The code reports reproducibility and completion separately from any such effect. This protocol and source SHA apply to the portable study. Freeze the intended native policy, runtime, response validation, timing mode and protocol before the final integrated comparison.
