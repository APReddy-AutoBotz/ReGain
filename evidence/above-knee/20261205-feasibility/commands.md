# Host checkpoint commands

Executed December 5, 2026 in the clean `D:\ReGain\final-sprint` checkout. The table uses the following PowerShell shorthands for the actual interpreter and evidence paths. The writers require new destinations. For reproduction use a fresh output directory and preserve the committed evidence.

```powershell
$py = '..\.venv\Scripts\python.exe'
$E = 'evidence/above-knee/20261205-feasibility'
```

| Command | Exit | Observation |
| --- | ---: | --- |
| `git worktree list --porcelain`, `git branch -avv --no-abbrev`, `git remote -v` in the outer sandboxed checkout | 1 each | Its Git pointer was on F:. Git reported `fatal: cannot chdir to 'F:/ReGain/.git': Permission denied`. The authorized read-only worktree and remote checks then exited 0. |
| `git ls-remote origin refs/heads/main refs/heads/codex/above-knee` | 0 | Remote main was `42fc2072`. The requested branch was new. |
| `git -C final-sprint rev-parse main origin/main HEAD` and `git -C final-sprint status --short --branch` from the outer workspace | 0 each | Both main refs matched remote main. The checkout was clean. |
| `git switch -c codex/above-knee main` | 0 | Created local experiment branch. |
| `& $py -m experiments.above_knee_calibration sign "$E/sign.json"` | 0 | First physical test. Geometry and both torque signs passed. |
| `& $py -m experiments.above_knee_calibration calibrate "$E/calibration.json"` | 1, then 0 | First attempt stopped before measurements. MuJoCo required a writable state array for `mj_setState`. The reader now copies the decoded archive buffer. Both repeats then matched exactly. |
| `git commit -m 'Freeze above-knee host feasibility protocol and G3 calibration'` | 0 | `533da74`, before scored runs. |
| `& $py -m unittest -v experiments.test_above_knee` | 0 | Two local motor/brake tests passed. |
| `& $py -m py_compile experiments/above_knee_feasibility.py` | 0 | Runner syntax check. Portable policy and guard library load also exited 0. |
| `git commit -m 'Add isolated host knee plant and matched feasibility runner'` | 0 | `4844467`, the measured revision. |
| `& $py -m experiments.above_knee_feasibility "$E/matrix"` | 0 | All 384 scheduled cells recorded. Original G3 final-hash comparisons in live K0 failed. |
| `& $py -m experiments.above_knee_reference "$E/matrix" "$E/g3-reference"` | 0 | Separate offline replay of ten archived right-to-left trajectories matched all G3 final states. |
| `& $py -m py_compile experiments/above_knee_readback.py experiments/above_knee_reference.py experiments/above_knee_tables.py` | 0 | Analysis modules compiled. |
| `git commit -m 'Score matched knee trajectories and verify the archived reference'` | 0 | `df952e7`, the scoring revision. |
| `& $py -m unittest -v experiments.test_above_knee sim.test_walker experiments.test_authority experiments.test_matched_host` | 0 | All 13 focused host tests passed. Captured output in host-tests.txt. |
| `& $py -m experiments.above_knee_readback "$E/matrix" "$E/analysis"` | 0 | Completed evidence readback. The mechanical gate returned NO-GO with PASS, PASS, FAIL, FAIL, FAIL. |
| `& $py -m experiments.above_knee_tables $E` | 0 | Four direction/fault reports written. |

Each commit used explicit file paths. The full measurement revision, host library digests and package versions are in the [manifest](matrix/manifest.json). The source for each trajectory and the physical termination are in the [session log](matrix/sessions.jsonl).
