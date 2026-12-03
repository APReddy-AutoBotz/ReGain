# Interrupted weight transfer | prospective host-only probe

This experiment asks whether ankle control measurably affects the response to a pause in prescribed hip and knee motion. The branch starts at the two-prosthesis merge `2b929910f77bd0351a27d281cc94f5b017d23eeb`. Commit this protocol before scoring. Use the existing host policy and supervisor libraries, the one-prosthesis free-pitch Walker, frozen G3 movement, and restricted right normal-load envelope of 0.80 times model weight. The horizontal spring-damper remains in place. The study measures a supported virtual weight transfer.

## Conditions

Use the five G3 horizontal root-velocity offsets in [the matched matrix](matched-host-v1.json), in m/s: −0.025, −0.0125, 0, +0.0125 and +0.025. Condition twice per offset using `matched_host.prepare`. Restore the same full integration state for all cue/arm pairs in a block. Record its SHA-256 and model weight. Arms are local active A, bilateral C, and passive, with identical host supervision and four solver steps per control update.

Use the existing smooth 640-step right-to-left transfer through cue step 200 or 400. At that completed step snapshot the four hip and knee **target angles**. Hold only those four references fixed for the next 400 solver steps at 0.0025 s/step. Leave the biological right ankle on its original G3 reference and the virtual left ankle under its assigned policy. Continue the same contact model, controllers, posture servos, supports, and sensor updates throughout. Time and generalized coordinates continue to evolve. The cue follows the completed solver step. Score steps cue+1 through cue+400 inclusive. There are 60 planned runs.

## Measurements

Record per-step normal and resultant ground-on-foot force (N) for each foot, applied horizontal support force (N), root-x velocity (m/s), torso pitch (rad), pitch rate (rad/s), step number, commanded ankle input and posture references. Check the original solver, nonfoot-contact and body aborts plus initial right stance. A rejected command stops simulation. Retain all observed samples and termination reasons. Missing observations never count as a full run.

For the post-cue window, report the maximum normal and resultant force separately for each foot, maximum absolute horizontal support, RMS horizontal support, and **signed horizontal support impulse** as the sum of the actual per-step applied horizontal forces times the solver step duration (N·s, positive along model +x). Report maximum absolute torso pitch and pitch rate. Settling requires 80 consecutive post-cue observations with absolute pitch rate ≤0.20 rad/s and absolute root-x velocity ≤0.02 m/s. Record the first qualifying interval's end step, if any. An aborted or incomplete run cannot qualify.

## Decision locked before scoring

Within each of the ten paired starts per cue, compute signed differences C − A and passive − A in peak post-cue right-foot resultant force. Use unrounded data. GO requires all 60 runs to complete and settle; the 20 C − A contrasts across both cue times must have the same nonzero sign and each have absolute magnitude ≥0.02 times model weight; the absolute passive − A difference must also reach that threshold for every contrast. Require matching initial-state digests for each contrast. Anything else is NO-GO. Report every signed contrast and the support impulse for each arm, even if a check fails. No threshold tuning, reranking or new native scenario follows this probe.

## Reproduction

With the project Python environment and compiled host libraries, run `python -B -m experiments.interrupt_probe runs/new-interrupt-probe` from the repository root. The runner will use a fresh directory. Compare run identities, state digests, raw trajectories, summaries and contrasts. File compression timestamps and wall clock execution metadata may differ. Deterministic repeats characterize the same model rather than independent participants.
