# QNX lockstep controller session

`regain-loop` is the QNX executable for the paired Walker causality probe. One invocation owns one session, generation 1, an immutable policy arm, model weight and synthetic envelope. The host launches it over a pinned private SSH connection, including an operator-authenticated multiplexed session. The host and guest use their own monotonic clocks. [Host protocol](../../protocol/native-loop.md) · [QNX cross-build](../../scripts/build-qnx.sh)

The launcher owns the supervisor channel, forks an ingress and a policy process, then runs the supervisor in the parent. Only ingress retains the host's stdin and stdout. The policy receives a validated, process-local sensor record through a single-writer pipe. Its only route for proposing a command is QNX message passing to the supervisor. Each child binds with its kernel-supplied PID before ingress sends READY.

Ingress reads one bounded v1 observation, checks the expected session and sequence, and registers the observed body state directly with the supervisor. The registration thread waits for its terminal reply. A separate ingress thread releases the sensor record to the policy only after an independent CHECK_REGISTERED reply for the same sequence. The policy's own reply acknowledges its proposal. Only the retained registration can deliver the approved value to ingress. The host still verifies identity, source, status, elapsed time, amplitude and slew before advancing MuJoCo.

The simulation uses a 10 ms control interval. The guest's experimental lockstep watchdog is 250 ms. Native client calls arm a 1 s SEND/REPLY timeout, subject to QNX unblock semantics, and each disposable process has a 45 s session limit. The host independently bounds response time. EOF after the last complete exchange asks the supervisor to stop. A malformed frame, failed request or process disconnect closes the session. A new run starts with new processes and a fresh session ID. Degraded continuation is disabled.

The causal probe reports the supervisor's actual reason and timestamps. The phase field is `UNREPORTED` because this first command path does not transport policy telemetry. The target fault probe exercises separate approval and withheld-proposal cases. [Native source](native_loop.cpp) · [Fault probe](supervisor_probe.md) · [Paired physics experiment](../../experiments/native_authority.py)


## Production scheduling

The three-process launcher derives its supervisor priority from the smaller of its assigned priority and 10. It requests FIFO scheduling for the supervisor at that level, ingress and its dispatch thread one level lower, and the policy two levels lower. Each role checks the configured scheduler, assigned priority and effective priority. Startup or dispatch fails closed if a required setting cannot be established. The production supervisor uses a fixed-priority channel so servicing a lower-priority sender preserves the watchdog thread's scheduling level. A dedicated comparator exercises both channel types with higher and lower senders. [Production readbacks and loaded comparator](../../evidence/g2/20261129-close/scheduling/)
