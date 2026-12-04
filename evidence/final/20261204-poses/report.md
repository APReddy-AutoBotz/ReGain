# Recorded pose reconstruction

T33 **PASS**, tested December 4 on Windows x64 from branch `codex/final-sprint`, base `c64fe1f6d9f238ba928fffc48aedf69e66e56b84`, with the working changes in this PR. Python 3.12.9, MuJoCo 3.3.7 and NumPy 2.5.5 reproduced the complete observations at all 1,300 native decision boundaries. The four presets reuse five distinct trajectories. Each replay applied 260 recorded, supervisor-approved command pairs to the retained initial state and ended at the native run’s final state digest after 1,040 solver steps. [Per-run digests and check output](t33-check.txt)

The page presents the pose, contact forces and signed horizontal support immediately **before** each recorded decision, aligned with its timeline and charts. Each capsule uses its measured planar endpoints and radius. A foot arrow uses the world-frame net ground reaction. When multiple floor contacts contribute, its origin is their normal-force-weighted position. At zero load its origin is absent. The archive records the SHA-256 of its original state, metrics and native frame files. [Generator](../../../scripts/reconstruct-replay-poses.py) · [Pose archive](poses.json.gz)

For T32, each trajectory includes fifty independently computed reference frames, including its first and last frames and the fault cycle. These references transform local geometry by MuJoCo body poses and check the leg endpoints against hip, knee and ankle hinges. The force vectors come directly from archived observations. The reference coordinates use the simulated sagittal plane, in metres. The browser check compares against these after accounting for the display’s illustrative sideways offsets. [T32 reference data](t32-reference.json.gz)

| Command from the checkout, using the pinned Python environment | Exit | Result |
| --- | ---: | --- |
| `python -B scripts/reconstruct-replay-poses.py` | 0 | Wrote both derived archives after validating the five native trajectories. |
| `python -B scripts/reconstruct-replay-poses.py --check` | 0 | Independently reran all five trajectories and compared both archives. [Output](t33-check.txt) |
| `python -B -m unittest studio.test_live studio.test_two_preview studio.test_recorded_replay.RecordedReplayTest.test_t30_generated_replay_and_scoring_windows` | 0 | Eleven tests passed, including workbench one-limb display forces compared with the next measured observation, and T30 generated replay checks. [Output](presentation-checks.txt) |

The pose reconstruction is host readback of the original native decisions. The live presentation tests use the existing transport double and conditioned previews. Native guest acceptance, rendered geometry, and frame rate have separate checks.
