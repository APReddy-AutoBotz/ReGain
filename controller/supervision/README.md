# Portable virtual command supervision

The G2 host experiment exercises the event-driven C++17 guard through its typed C interface. A single event consumer owns one pending request. The C++ code reads the event's monotonic time on every dispatch. At the exact deadline the pending request ends with STOP, including when a proposal arrives first. Clock regression also stops a pending request. The caller independently validates the observation frame before registering its sequence, simulation time, torso pitch and COM height. The policy receives its own observation only after registration succeeds. [Core](guard.cpp) · [ABI](guard.h)

The model limits are ±0.5 dimensionless left-ankle input, a maximum change of 2 input units/s over a configured control interval, minimum COM height 0.55 m and maximum absolute pitch 0.60 rad. The two body limits come from the G1 transfer protocol. Load-envelope exceedance is an experimental outcome. A valid command cannot predict the next contact force. [Frozen body limits](../../experiments/authority-v1.json)

The host step gate checks its own monotonic elapsed time, the expected supervisor source, session, generation, sequence, opaque host token, status, joint command and slew. It consumes an approval once before calling the virtual plant. A plant exception latches STOP. In the HOST-ONLY loop a dedicated daemon thread handles policy computation through a capacity-one mailbox. During a policy hang, the host can time out and leave the simulation paused. A worker blocked inside nonreturning code can persist until process exit. Each trial closes its loop to release ordinary idle workers. [Gate and loopback](../../protocol/host_gate.py)

This evidence uses a single Windows process and a typed in-memory supervisor response. The local adapter supplies distinct fixture peer IDs and a private response source. The QNX adapter must resolve sender identity from the receiving channel, map the active session/generation, retain the pending receive ID, service native deadline pulses, resolve unblock/disconnect events and handle failed delivery. Bounded network response decoding, native kernel scheduling, peer isolation and native IPC remain to be exercised. No degraded continuation is enabled.

With the existing host Clang toolchain configured, run the following from the repository root:

```powershell
.\.venv\Scripts\python.exe -m controller.core.build_policy guard
.\.venv\Scripts\python.exe -m unittest -v protocol.test_host_gate protocol.test_observation
```

The Windows builder uses the Clang/LLD pair from `ANDROID_NDK_HOME` or PATH. The binary, whose target is Windows x86-64, is regenerated under ignored `build/`. [Build integration](../core/build_policy.py)
