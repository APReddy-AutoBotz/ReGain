# Sustained native bilateral feedback smoke

C and C-ablation each obtained 120 consecutive QNX approvals and advanced 480 MuJoCo steps (1.2 simulated seconds). Both SSH channels exited 0. The arms used identical G1 integration states, the same free-pitch walker and posture driver, and a 0.8-body-weight synthetic right normal-force envelope. Each command was held for four 2.5 ms substeps. [Input hashes and command](manifest.json) · [Results](result.json)

| Measurement | C | C-ablation |
| --- | ---: | ---: |
| Approved virtual ankle command, cycle 11 | −0.07398 | −0.05454 |
| Right resultant at end of cycle 11 | 262.66 N | 264.92 N |
| Approved virtual ankle command, cycle 50 | −0.32246 | −0.11638 |
| Right resultant at end of cycle 50 | 226.28 N | 253.72 N |
| Maximum right resultant across all 120 control endpoints | 273.71 N | 273.71 N |

Both feet first registered contact and at least 5% of model weight at sample 10. The guest reported phase as `UNREPORTED`. At sample 11, the measured inputs still matched and the approved commands first diverged. The largest pointwise difference in right resultant was −27.44 N (C minus C-ablation) at cycle 50. The shared earliest load peak produced equal maxima across the 120 control endpoints. This smoke covers one matched partial transfer in lockstep. [Raw native requests, decisions and post-step observations](cycles.jsonl.gz)

An independent host replay reapplied all recorded approvals against the monotonically increasing G1 driver. All 240 before/after observation pairs and pre-interval integration-state hashes matched exactly. The six host adapter tests passed, including an explicit regression for driver progression. The earlier run repeated the first four posture-driver steps on every cycle and is preserved separately. [Readback code](readback.py) · [Readback results](readback.json) · [Host regressions](host-regression.txt) · [First attempt audit](../20261129-native-ssh-feedback-01/audit.md)

To repeat from the checkout with an authenticated SSH master, run the following using an unused output directory.

~~~powershell
.\.venv\Scripts\python.exe -m experiments.native_feedback evidence/g2/new-native-feedback --ssh-control-runtime qsti-20261128-a
~~~
