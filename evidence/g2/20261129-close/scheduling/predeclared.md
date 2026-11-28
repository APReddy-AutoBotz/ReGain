# Native scheduling comparison frozen before the guest trials

The input is one valid, synthetic registration and one fixed candidate of 0.01, delivered through the production supervisor and guard. The comparison measures guest scheduling and independent timeout progress. MuJoCo advances in a separate experiment. The fixture is linked separately from the production controller. [Fixture](../../../../controller/qnx/scheduling_probe.cpp)

## Matrix and acceptance

Run one smoke case without the load process. Then execute 3 repetitions of each combination of two channel modes, two sender arrangements, two load settings and two fault conditions. The 48 fresh processes run in deterministic order, cell `(index + 5 × repetition) % 16`. The low four bits select load, fixed channel, higher senders and withheld proposal, respectively. Keep every row and the whole-suite exit. One native matrix invocation holds the test runner’s shared console lock.

Let L be the smaller of 10 and the launcher's assigned priority. The supervisor uses SCHED_FIFO at L−2. In the higher arrangement, ingress and policy use FIFO at L and L−1. In the lower arrangement they use L−3 and L−4. The collection thread uses the ingress level. All participating threads set and query their own CPU-0 runmask. A missing permission, unavailable CPU cluster or unsuccessful readback fails the fixture. Each role column reports requested, assigned, effective, scheduling policy, observed CPU mask and setup error.

The load condition introduces one additional ordinary guest process at SCHED_RR, L−2, pinned to the same vCPU. It runs a deterministic integer recurrence for bursts of 6 ms of guest wall time and sleeps 4 ms, for at most 2 s per case. The worker samples its thread CPU-time clock after each 1,024 operations. Ingress reads this counter before starting registration and after receiving the terminal reply. A loaded case needs measured CPU consumption of at least 5% of that interval. Total worker CPU time, wall time and arithmetic checksum are also recorded. The no-load cases create no burner. Guest OS background activity is uncontrolled. [QNX processor affinity](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/t/threadctl.html) · [QNX CPU accounting](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.prog/topic/timing_execution_times.html)

A successful approval requires registration acknowledgement at the expected effective priority, a 30 ms synthetic policy delay, one 0.01 approved candidate before the 250 ms watchdog, and a non-applicable acknowledgement to the policy caller at the expected priority. The retained ingress reply must also show that priority. Fixed channels must report L−2. Inherited channels must report the relevant sender's configured level. Withheld proposals must yield STOP with TIMEOUT, zero control, and measured guest service time of at least 250 ms. The timer wake can be handled after its nominal expiry, so record overshoot. Each client request has a 1.5 s timeout; each case process has a 4 s wall alarm and child processes 3 s. No privilege changes, system-wide load, or realtime upper-bound claim.

The additional production controller uses a fixed-priority channel, FIFO supervisor at L, ingress/dispatch at L−1 and policy at L−2. It checks and reports role readbacks at startup or first dispatch while preserving the framed stdout ABI. The existing native inheritance comparison justified the fixed channel to preserve the supervisor's priority on lower-priority requests. Production feedback is verified in a separate experiment.

## Build and commands

```sh
. ~/qnx800/qnxsdp-env.sh
q++ -Vgcc_ntox86_64_cxx -std=c++17 -D_QNX_SOURCE -O2 -Wall -Wextra -Werror controller/qnx/scheduling_probe.cpp controller/qnx/supervisor_service.cpp controller/supervision/guard.cpp -o build/qnx/scheduling_probe
python3 scripts/qnx-guest-probe.py --runtime qsti-20261128-a upload build/qnx/scheduling_probe
python3 scripts/qnx-guest-probe.py --runtime qsti-20261128-a --seconds 12 run build/qnx/scheduling_probe smoke
python3 scripts/qnx-guest-probe.py --runtime qsti-20261128-a --seconds 240 run build/qnx/scheduling_probe matrix
```

Initial fixture ELF SHA-256 is `7d694819ab61ec85e97cf440d096dac412f1b15a9d95a10e772e9a2a6b5aa8c5`. Source and ELF digests are retained per invocation. Further attempts after any protocol or harness correction remain separately identified.