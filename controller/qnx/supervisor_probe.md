# Native supervisor acceptance probe

The probe runs one synthetic transaction per invocation. A launcher forks three children and gives the supervisor the actual ingress and policy PIDs. Ingress binds to the supervisor, registers the observation from a collector thread, and dispatches work only after a second thread receives REGISTERED. The policy supplies a fixed dimensionless candidate for the approval case. During the hang case it receives the dispatched work and deliberately withholds its proposal while keeping its connection open.

## Build

In Ubuntu with the licensed x86-64 QNX SDP environment active, from the repository root:

```sh
q++ -Vgcc_ntox86_64_cxx -std=c++17 -D_QNX_SOURCE -Wall -Wextra -Werror -O2 \
  controller/qnx/supervisor_probe.cpp controller/qnx/supervisor_service.cpp \
  controller/supervision/guard.cpp -o build/qnx/supervisor_probe
```

The Ubuntu cross-build exited 0 on November 28, 2026. `file` identified an x86-64 ELF PIE using `/usr/lib/ldqnx-64.so.2`. The locally generated executable had SHA-256 `13b1cb4b8e7d90500ab496be3903e4eac785a233cdae00c54fe09fe5555e1d40`.

Deploy the resulting executable to the local QNX guest and run:

```sh
./supervisor_probe approve
./supervisor_probe hang
```

The optional final argument `fixed` selects a channel with fixed priority. Every run prints peer PIDs, the registered dispatch, terminal status/reason/command, guest monotonic receipt and decision times, the server's reported assigned/effective priority, child wait statuses and its exit disposition. Exit 0 requires all three children to exit successfully and the service to return the expected result. Inherited and fixed configurations in this small fixture do not constitute a scheduler stress test.

The approval case expects a single RG_APPROVED response carrying `0.01` for ingress. Policy receives a non-command acknowledgement. Ingress ends the session explicitly. The hang case requires RG_STOP/RG_TIMEOUT, a zero command field and at least 500 ms of elapsed guest monotonic time. That 500 ms is a probe budget. Client sends use separate 5 s SEND/REPLY timeouts. The launcher independently kills and reaps its own remaining children on startup failure, a failed child, or a 15 s post-launch watchdog expiry. Native unblock handling still depends on server progress.

This probe exercises the IPC approval path without advancing MuJoCo or running policies A/B/C. A cross-build alone provides no guest execution, priority, liveness or integrated G2 evidence. [Source](supervisor_probe.cpp) · [Supervisor contract and remaining native cases](supervisor_service.md)
