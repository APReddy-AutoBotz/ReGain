# Planar Walker plant for G0-B

ReGain uses the dm_control 1.0.34 Walker, commit `3831fa523c160fe653d83a829d0a0c59715f5725`. Walker has two separately actuated ankles, identifiable foot and floor collision geometry, and sagittal-plane root motion. The probe loads its unmodified MJCF and common include files directly in MuJoCo. The upstream Python environment and RL task are unused. Source hashes, license, and attribution accompany the assets. [Source inventory](../sim/third_party/dm_control/SOURCE.md)

## Mechanics and measurements

The plant has a torso, paired thighs, shanks and feet modeled as capsules. Each leg has a hip, knee and ankle hinge with positive axis along local −Y. The root translates in X and Z and pitches about +Y. Planar kinematics exclude lateral translation, roll and yaw. The resulting out-of-plane constraint reactions are unmeasured. Floor and limbs share MJCF friction parameters (0.7, 0.1, 0.1). Self-collision is filtered out. Joint damping is 0.1 and armature is 0.01 for leg hinges. The upstream timestep is 0.0025 s. Additional virtual support acts only in horizontal translation and pitch using bounded spring-dampers at the root. Applied horizontal force, pitch moment, and root vertical force are recorded each sample. [MJCF](../sim/third_party/dm_control/walker.xml)

The fixed virtual posture driver targets zero angles using PD control at the three right hinges and at the two proximal left hinges. It receives each hinge's own position and velocity. The motor gear converts the requested model torque into dimensionless control, clamped to [−1, 1]. The left ankle accepts a separate dimensionless model control with gear 20. G0 sets it to zero for stance and applies a single bounded change in a separate HOST-ONLY probe. This symmetric, synthetic body is a mechanics fixture for investigating independent ankle actuation. It contains no anatomical, clinical or tissue-pressure model. [Plant and driver](../sim/walker.py)

The vertical component of the summed world-frame floor-on-foot force is the normal force. The 3D norm of that same sum is the resultant. The contact transform uses the solver's contact-frame basis and the order of the two geometry IDs. The probe includes active floor contacts involving each designated foot and counts other floor contacts separately. An additional test checks the sign and horizontal shear against independently accessible per-body external wrenches. Each recorded observation recomputes derived state and forces at the post-integration pose. [MuJoCo contact structure](https://mujoco.readthedocs.io/en/3.3.7/APIreference/APItypes.html#mjcontact) · [Force extraction](https://mujoco.readthedocs.io/en/3.3.7/APIreference/APIfunctions.html#mj-contactforce)

## Frozen feasibility checks

Two independent resets start in the upstream default pose and execute 1,600 steps. Every sample of the final 200 steps must meet the stance criteria. These include weight balance within 1%, at least 2 N upward on each foot, root/joint speeds below 0.05 in their native SI units, and torso pitch below 0.03 rad. The limits detect gross unit, sign, support and settling errors for this specific model. A 0.10 m vertical pose change should remove both GRFs. The two settled integrator states must be identical before a dimensionless 0 vs +0.2 ankle input produces a detectable position and velocity difference one physics step later. These are G0 feasibility criteria. Supported transfer and the T15 opposite-limb loading threshold require a separate predeclared experiment. [Frozen limits](../sim/g0-criteria.json) · [Headless probe](../sim/g0_probe.py)

## Measured G0-B result on Windows

G0-B passed on MuJoCo 3.3.7, NumPy 2.5.5 and Python 3.12.9. The compiled Walker mass was 28.540322 kg (torso 10.673037 kg, each thigh 4.057891 kg, shank 2.781357 kg, foot 2.094395 kg). The actual solver configuration was Euler integration, Newton solver, pyramidal friction cone, 100 iteration limit, tolerance 1e−8, gravity −9.81 m/s² along Z. Both feet and floor used identical friction parameters.

In two 4 s resets, the final 0.5 s of each run gave identical measured rows. Minimum individual foot normal force was 139.81 N, with combined vertical balance error at most 2.81e−9 of the 279.98 N weight. The spring-dampers supplied up to 0.09689 N horizontally and 0.01315 N·m in pitch with zero vertical support during this window. Lifting the model eliminated both GRFs. From equal settled states, changing the left ankle control from 0 to +0.2 changed its position by 4.5693e−5 rad and velocity by 0.018277 rad/s in the next physics step. Opposite-limb transfer and meaningful control authority remain open. [Run and raw samples](../evidence/g0-b/20261128-stand-01/report.md)

From the repository root on Windows x64, use an approved isolated Python 3.12 environment. Install the recorded dependencies in that environment and select a fresh output directory for each run.

```powershell
.\.venv\Scripts\python.exe -m pip install -r sim/requirements-win-py312.txt
.\.venv\Scripts\python.exe -m unittest -v sim.test_walker
.\.venv\Scripts\python.exe -m sim.g0_probe runs/my-first-stand
```
