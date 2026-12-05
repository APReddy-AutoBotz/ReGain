# Above-knee preview v1.0 feasibility protocol

Host-only, planar, supported transfer. Base main is `42fc2072989ba59aebd900e721148ea433c82392`. The question is whether failure of a separately commanded left knee has a reproducible mechanical consequence, and whether a finite passive brake contains it without shifting effort to the harness or prescribed joints. This experiment measures forces on the virtual plant.

## Calibration before scoring

The static probe shortened hip-to-ankle distance from 0.9500 to 0.9177 m at −30°. At rest, −1 and +1 N·m gave −7.5751 and +7.5751 rad/s². Flexion is negative, extension positive. The joint range is −150° to 0°.

Read both archived G3 nominal A, offset-zero right-to-left repeats. Restore the recorded integration state, advance the original Walker with the recorded commands, verify every observation and final state digest. A loaded pose has left normal force strictly above 50% of model weight, or 139.99027970583077 N. Evaluate the *static* external flexion moment on the shank and foot at every loaded physics sample. Sum distal gravity moments and floor-on-foot contact moments about the knee, including the contact couple and each force's actual point of application. Project onto the knee axis and retain positive extension demand. This is a quasi-static free-body calculation using measured dynamic contact loads. It excludes inertial terms.

Both repeats peak at step 369, with left normal force 294.2895 N. The fixed 0.5×, 1.0× and 1.5× capacities are 8.86796157489596, 17.73592314979192 and 26.60388472468788 N·m. The first **control observation** over the threshold is cycle 83 (215.8328 N after 37.0299 N at cycle 82). Use cycles 41 and 83 for every direction, offset and profile. Faults start before the first integration of those cycles at transfer times 0.400 and 0.820 s. [Preflight evidence](../evidence/above-knee/20261205-feasibility/calibration.json)

## Fixed plant and arms

Keep the free-pitch Walker, horizontal root spring-damper, all masses, contacts, limits, references and ankle mechanics. K0 uses the original TransferWalker. K1–K3 remove just the left knee from the set receiving prescribed driver torque. The left hip and all three right joints keep their original actuator laws throughout. The left ankle uses the existing host Arm A policy and approval gate at 100 Hz, ±0.5 control and 2 control units/s slew from zero. Conditioning uses G3's zero ankle command.

The active local knee impedance is 140 N·m/rad and 8 N·m·s/rad, with the original moving knee angle reference and zero velocity target. Clip the command to ±40 N·m. Update the applied motor torque by the exact discrete first-order response to the held command, time constant 0.010 s, once per physics step. Keep the model's 0.1 N·m·s/rad knee damping and add 0.15 N·m regularized dry friction opposing motion, with tanh transition speed 0.02 rad/s. On loss immediately disconnect and clear motor torque for the remainder of the run.

| Arm | Left knee |
| --- | --- |
| K0 | Original prescribed knee, including its original passive mechanics. |
| K1 | Local motor active throughout, including conditioning. |
| K2 | Local motor lost at the fault. Unprotected research baseline with bearing damping and friction. |
| K3 | Same loss, then fixed one-way stance resistance. All three capacities at 0 and 50 ms engagement delay. |

Use an elasto-plastic friction element with 1,500 N·m/rad pre-slip stiffness and a unilateral torque interval from zero to its fixed capacity. Initialize zero deflection at engagement. Flexion loads the element elastically until capacity. Additional flexion moves the friction surface at capped torque, recording slip. Extension unloads stored strain and then moves freely. Thus the element can hold a static moment with finite angular deflection. Finite joint motion and slip remain possible. No kinematic lock. The brake law takes only knee angle, its fixed parameters and the scheduled engagement signal.

## Matrix and measurements

Use G3's 2.5 ms step and four substeps per ankle approval. Condition each configuration at its own step size, using the original 1 s posture ramp and 3 s hold. Initialize all fault arms from the same conditioned active-knee state including the motor state. Add root-x velocity offsets −0.025, −0.0125, 0, +0.0125 and +0.025 m/s after conditioning. Mirror only the reference phase for left-to-right. Each transfer lasts 1.6 s plus 1 s terminal hold. Use both G3 right normal-force envelopes (1.0 and 0.8 model weights), one repeat per cell. Nine arms × two directions × two fault times × five offsets × two envelopes gives 360 primary cells. K0/K1 use the assigned fault time only as a measurement boundary. Require K0 right-to-left final integration hashes to match the corresponding recorded G3 A runs. Left-to-right K0 uses the same mechanics with the reverse reference.

Use the frozen G1 per-step aborts, including solver warnings, nonfinite state, nonfoot ground contact, COM height below 0.55 m and pitch magnitude above 0.60 rad. Record ankle gate STOP and partial trajectories. Initial source normal must be ≥0.70 model weight. Throughout the final 0.2 s the receiving foot must carry ≥0.70 weight, total normal ≥0.85 weight, |pitch| ≤0.10 rad and |pitch rate| ≤0.20 rad/s. Score envelope excess in the original inclusive 0.4–1.2 s window using the physical right foot in both directions. Report peak, time above, and integral of positive excess.

Retain every primary and half-step run, including early stops. For the post-fault interval, measure end-of-step samples strictly after fault onset through termination. Use right-endpoint sums. Maximum additional flexion is the maximum positive simultaneous K1 angle minus trial angle in degrees, over their common interval. For paired right-foot peak differences, truncate both force series at the earlier termination. Report full observed peak resultant, maximum positive consecutive-sample loading rate (include the onset sample as predecessor), and resultant impulse for each foot. Record peak flexion speed, contact with the −150° flexion limit or 0° extension limit separately (geometric crossing, within 1e−8 rad), peak applied brake torque and duration of plastic flexion slip. Record peak absolute horizontal support, RMS and absolute impulse, peak absolute pitch and pitch rate. For each prescribed left hip, right hip, knee and ankle, report peak absolute actuator torque, seconds at full actuator capacity (1e−8 N·m tolerance), signed and absolute work from applied torque times angular displacement. Log motor, brake, bearing, drive and contact channels at each step. Include completion and termination for every cell. An absent interval is missing, never zero.

At zero offset repeat K2 and K3 1.0×/0 ms at 1.25 ms and repeat K1 as their matched reference in both directions, at both faults and envelopes (24 cells). Double all step counts, including setup, terminal dwell and original metric window. Preserve the physical trajectory, 10 ms ankle period, capacity, delays and motor time constant. Report coarse, fine, absolute and relative change for every metric, including binary outcomes. For comparison, a zero denominator gives 0% only if both values are zero within 1e−8 SI and otherwise an unbounded change.

## Gate

All five conditions must pass. Missing required measurements preclude GO. No tuning after scoring starts.

1. Every primary K1 cell completes.
2. In at least one direction at cycle 83, every offset consistently exhibits ≥15° K2 additional flexion, or every offset exhibits a same-signed change in K2 opposite-foot peak of magnitude ≥0.05 model weight versus K1. Require the finding in both envelopes for the qualifying direction.
3. K3 1.0×/0 ms completes every primary cell and its maximum additional flexion is ≤50% of K2 in each matching cell.
4. In every 1.0× K3 cell at both delays, absolute post-fault horizontal support impulse is within 25% of K1. Each prescribed driver's saturation duration is ≤its K1 duration. Use a floating-point tolerance of 1e−8 SI.
5. At half step the GO-relevant quantities change by ≤10% each: K1 and K3 completion, K2 and K3 maximum additional flexion, K2 paired opposite-foot peak change, K1 and K3 support impulse and individual driver saturation durations. Check the corresponding support and flexion comparisons and retain any gate-threshold flips. Timing sensitivity at the 50 ms delay is outside the requested matched half-step check.

Produce offset-level results plus a table for each direction and fault, with driver detail and half-step deltas. A NO-GO closes the preview with three roadmap sentences supplied in the report. A GO produces a two-day integration plan for owner review. Both outcomes stop at the host feasibility gate.
