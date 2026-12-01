# HOST-ONLY Walker stance and command response

G0-B PASS. Run `20261128-stand-01` finished 2026-11-28 12:44 UTC / 18:14 IST. T02 (R-02, R-03) passed on the chosen model. T03 (R-02, R-06) has host plant evidence only. QNX-originated control, transfer completion and T15 remain NOT RUN in this experiment. Review prepared by Codex for owner review.

| Preconditions and procedure | Recorded outcome |
|---|---|
| Branch and checkout | `codex/g0-feasibility`, `0d0042765fee81254e9bcce6a2c8b1ff483d7010`. Frozen criteria commit `41a0623` preceded physics execution. |
| Working-file difference from checkout | The first run included the added manifest writer in `sim/g0_probe.py`, SHA-256 `32b29bf8089dfd8a36bcc04d347efaff191ad34a15e138c048aeca539621fc2d`. Physical integration, comparison and thresholds matched the checkout. |
| Initial conditions and driver | Two separate full MuJoCo model/data resets, upstream MJCF default pose, zero velocities, fixed five-joint PD posture driver, horizontal/pitch support and left ankle control 0. No stochastic input or synthetic capacity envelope is used in this stance probe. |
| Solver, model, support and clock | MuJoCo 3.3.7 lockstep. 0.0025 s step. Host monotonic tokens in observations. Solver-computed force in N in world axes. Limits and full input hashes in [manifest](manifest.json), [provenance](../../../docs/model-provenance.md) and [frozen acceptance](../../../sim/g0-criteria.json). |
| Raw artifacts | [400 final-window rows across two resets](stance.csv), [four measured v1 before/after samples](command-pair.json), [individual checks and metrics](result.json). |

Commands run from the repository root:

```powershell
.\.venv\Scripts\python.exe -m sim.g0_probe evidence/g0-b/20261128-stand-01
.\.venv\Scripts\python.exe -m unittest -v sim.test_walker
.\.venv\Scripts\python.exe -m pip freeze
```

All three commands exited 0. The probe printed the contents of `result.json`. The four unit tests passed in 0.548 s. These independently checked asset hashes, control ownership and bounds, the measured observation against the host codec, and shear/normal force against MuJoCo's external body wrench. Subsequent encode/decode checks recovered the four stored observations exactly, with 866, 862, 866 and 858 bytes per frame including the header. [Python environment](../../../sim/requirements-win-py312.txt)

Each 4 s reset contributed 200 final-window samples, with zero difference across repeat trajectories. Minimum per-foot normal force was 139.81067 N. Maximum vertical force residual divided by model weight was 2.8061e−9. Maxima in the final window were 0.09689 N horizontal external support, 0 N vertical external support and 0.01315 N·m pitch support. Raising the root by 0.10 m removed all foot GRFs. From equal integrator states, the 0 and +0.2 left ankle inputs produced an absolute next angular velocity difference of 0.01827713 rad/s and angular position difference of 4.56928e−5 rad. No solver warnings or other floor contacts occurred in the checks. This supported double-stance probe cannot establish transition-window loading or stability during transfer.

The [second run](../20261128-stand-02/manifest.json) used the fully committed probe at `800fb6497d94598f0d5ae0d97aae3fec74e8a2cd`. `git diff --exit-code 800fb64 -- sim/g0_probe.py sim/walker.py sim/g0-criteria.json protocol/observation.py` exited 0. We reran `.\.venv\Scripts\python.exe -m sim.g0_probe evidence/g0-b/20261128-stand-02` (exit 0). Its [400 raw samples](../20261128-stand-02/stance.csv) and [result JSON](../20261128-stand-02/result.json) were byte-identical to the first run. All four [before/after observations](../20261128-stand-02/command-pair.json) also matched after excluding their host monotonic tokens.
