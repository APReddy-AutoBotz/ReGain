# Registered request loss and explicit restart

Two five-run series passed on QNX 8.0.0 and Windows MuJoCo 3.3.7. Each began with the same conditioned G1 Walker integration state. The host counted calls to the real physics step and compared the entire integration-state digest and simulation time on both sides of the request. [Acceptance plan](plan.md) · [First audit](audit-01.json) · [Final audit](audit-02.json)

| Native event after observation registration | Host STOP reason | QNX process exit | MuJoCo steps, request / retry |
|---|---|---:|---:|
| Policy exited | DISCONNECTED | 1 | 0 / 0 |
| Policy held its proposal for 750 ms | TIMEOUT | 1 | 0 / 0 |
| Supervisor exited | guest stream disconnected | 143 | 0 / 0 |

The trigger appears in native stderr after the policy received dispatched work. Both attempts in each faulted session ended with the same reason. Pending work cleared and the state digest and simulated time stayed identical. The 250 ms guest watchdog and 25 s host console budget were measured on separate clocks. [Policy exit](policy-exit-02.json) · [Policy hold](policy-hang-02.json) · [Supervisor exit](supervisor-exit-02.json) · [Guest trigger and exit example](supervisor-exit-02.stderr.txt)

Two new session IDs then ran the ordinary production controller. From identical state the supervisor approved −0.02 for local active control and 0 for passive control. Each advanced four 2.5 ms steps. The next virtual ankle velocities differed by 0.004390193089104357 rad/s and the angles by 0.00003119492377259142 rad. [Active run](reset-active-02.json) · [Passive run](reset-passive-02.json)

The final series used the standard production build for the controls and a separate test-only binary for the three deliberate faults. Each binary's hash appears in the run records and guest upload receipts. The first series used the separately linked production build recorded in its audit. The counters, simulation state and native exit records can be checked offline. [Build commands and hashes](final-build.txt) · [Production upload](final-regain-loop-upload.txt) · [Fault-fixture upload](final-regain-loop-loss-upload.txt)

From the checkout root, run `python -B evidence/g2/20261129-close/pending/audit.py evidence/g2/20261129-close/pending 02` to verify the final series, or use `01` for the first. Both audits exited 0. The live command is `python -B -m experiments.native_pending_faults CASE ELF NEW_RESULT_JSON --runtime qsti-20261128-a`. Use `build/qnx/regain-loop-loss` for the three faults and `build/qnx/regain-loop` for the final controls. The JSON records contain the session ID, model version and ELF hash. [Host test](../../../../experiments/native_pending_faults.py)
