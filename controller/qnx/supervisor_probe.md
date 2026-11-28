# Native supervisor acceptance probe

The initial guest trial and repeat each passed six approval/fault cases and the fixed-priority comparator. The original default-priority case failed its fixture assertion twice. The corrected probe passed both the inherited and fixed cases on the same guest, recording effective server priorities 9/8/8 and 10/10/10. The native report retains the original failures, target measurements and revised build hash. [Native fault and scheduling trials](../../evidence/g2/guard/native-20261129.md)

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

## Additional native fault and scheduling cases

The extended source cross-compiled on November 28, 2026. The exact build command below exited 0. The extended ELF had SHA-256 `d48679e3b5d3267d83bc4824598a2c901b26d99accafd51cbda09ee94867f4d5`. The original binary and hash above belong to the initial approve/hang probe.

```sh
q++ -Vgcc_ntox86_64_cxx -std=c++17 -D_QNX_SOURCE -Wall -Wextra -Werror -O2 \
  controller/qnx/supervisor_probe.cpp controller/qnx/supervisor_service.cpp \
  controller/supervision/guard.cpp -o build/qnx/supervisor_probe_extended
```

After deployment, collect stdout, stderr and the exit code of **each** independent guest run. A failed assertion remains a failed trial.

| Guest command | Required observation |
|---|---|
| `./supervisor_probe_extended stale` | Ingress receives EPERM for making a proposal. Policy receives ESTALE for a skipped sequence and stale generation. One eligible proposal produces one approved ingress result. Resending the settled proposal yields ESTALE. |
| `./supervisor_probe_extended cancel` | The ingress dispatch thread cancels the registered request. Its collector gets one STOP/CANCELED terminal reply, the cancel sender receives a STOP acknowledgement and the service exits ECANCELED. |
| `./supervisor_probe_extended disconnect` | The bound policy detaches its connection after receiving dispatched work and stays alive. Ingress receives STOP/DISCONNECTED, and the service exits ENOTCONN. |
| `./supervisor_probe_extended unblock` | The collector's 200 ms client timeout expires before the 500 ms service deadline. The service detects the kernel's pending-unblock flag and completes the held send with ECANCELED. No approved reply is delivered. |
| `./supervisor_probe_extended priority` | Supervisor keeps the launcher's assigned priority. Ingress and policy lower their own priorities by one and two. At dispatch and proposal processing, the recorded server effective priorities must equal the corresponding client levels. |
| `./supervisor_probe_extended priority fixed` | With the same process priorities and fixed channel priority, the recorded server effective priority must equal its assigned priority. |

Both priority cases keep the current scheduling class, read back requested and actual priorities, and require a real separation between sender and server. If there is insufficient room below the current priority they return 77. Compare their guest records under matching VM settings before drawing conclusions about inheritance.
