# Portable Walker policy worker

This worker proposes one dimensionless left-ankle input per observation. Its reference plant is the free-pitch, horizontally supported Walker accepted at G1. The portable logic runs in C++17 and the host test runner calls it through a small in-process C ABI. A fresh worker starts with zero command and empty phase and exposure history. Command approval, sequence ownership, timeouts and simulation stepping belong to the supervisor and runner. A rejected or missing approval ends the run. The proposal history assumes earlier proposed commands were applied unchanged.

## Observations and arms

The phase estimator uses each foot's solver contact flag and upward normal force divided by model weight. Entry requires contact and at least 0.05 model weights. Exit occurs below 0.025 model weights or on loss of contact. A phase change takes two consecutive observations. Outputs are right support, left support, double support and unknown. Invalid input resets the standalone estimator to unknown. The worker rejects invalid observations before proposing. These are contact classes for a supported transfer.

| Arm | Candidate inputs and rule |
|---|---|
| A | Local virtual ankle impedance, with target angle and velocity both zero. Gains are 1.1 units of ctrl/rad and 0.06 units of ctrl/(rad/s). |
| B | Same gains. The target comes from the observed right ankle angle and velocity, bounded to ±0.35 rad and ±2.5 rad/s. Both model hinges use the same axis convention. |
| Phase | A fixed −0.18 input in observed double support, zero in the other phases. |
| C | Local impedance with a negative load adjustment in observed double support. The G1 sweep established the adjustment direction for this transfer. The magnitude depends on current and accumulated right-foot loading, left-foot engagement and body motion. Unknown phase requests zero. |
| C-ablation | The C computation masks continuous right normal and resultant loads before updating the adjustment and exposure memory. It retains categorical phase, local ankle and left/body signals and the same coefficients. |
| Passive | Zero virtual ankle motor input. The model's intrinsic damping still acts. |

All active commands use a ±0.5 dimensionless amplitude bound and a 2.0 ctrl/s slew bound. At a 10 ms policy period the maximum change is 0.02. The worker receives no reference schedule and reads no wall clock, user identity, actual hardware or external service. A and B report the common phase for telemetry, while their candidate values depend only on the inputs in the table.

## Objective and limitations

The two synthetic normal-force envelopes are 1.00 and 0.80 model weights. Changing this configured target leaves the virtual right leg's torque capacity, driver gains and reference movement identical. The study evaluates sensitivity to a loading objective. Mechanical restrictions would require a separately identified change in the plant or driver and a new matched protocol.

C combines instantaneous positive excess normal force, positive resultant force above 0.90 model weights, bounded accumulated excess, and consecutive time above the normal envelope. Its exposure integral has a one-second decay time, and its dwell accumulator caps at 0.5 s. The combined adjustment caps at 0.38 ctrl. Left-foot engagement scales the adjustment up to full strength at 0.14 model weights. Pitch, pitch rate and horizontal COM speed attenuate the intervention as body motion grows. Outside double support, C returns to local posture assistance. When resultant force is unavailable, the policy uses upward normal force as a lower-bound substitute for the peak indicator. The synthetic envelope always applies to normal force. [Policy equations](core/policy.cpp)

Completion and stability are experimental guard criteria. Actual horizontal harness reliance must be measured by the runner because the v1 observation omits harness force. COM velocity is an attenuation signal and cannot quantify external support. The workload also reports normal envelope duration, integral and peak excess alongside peak resultant, body metrics, support, terminal stance and control smoothness. Coefficients were selected as deterministic engineering hypotheses, using G1 only for the sign of the load response. They have no demonstrated superiority. Final policy tuning, matched native comparisons, scheduling permissions and timing evidence remain open.

## HOST-ONLY build and verification

The Windows test used Python 3.12.9, installed Android NDK 28.2.13676358 Clang 19.0.1 and LLD. The compiler's explicit target was x86_64-pc-windows-msvc, and the resulting 64-bit Windows library has no OS or CRT imports for its controller arithmetic. Set ANDROID_NDK_HOME to the existing NDK location on the test machine, or supply clang++ and ld.lld on PATH. Build from the repository root.

```powershell
.\.venv\Scripts\python.exe -m controller.core.build_policy policy
.\.venv\Scripts\python.exe -m unittest -v controller.tests.test_policy
```

The helper records compiler and linker invocations on stdout. Only its Windows build was executed here. The initial build and six policy tests both exited 0. Tests exercise both directions of phase onset, contact hysteresis, invalid and absent contacts, synthetic envelope and continuous right-force responses, integral/dwell effects, body attenuation, feature isolation, passive and phase alternatives, candidate bounds, slew, invalid input, reset and deterministic repeats. Coverage is portable T04 and T05. Native T03 and the G2 integration gate still require an actual QNX policy and independent supervisor. [Tests](tests/test_policy.py) · [Build helper](core/build_policy.py)
