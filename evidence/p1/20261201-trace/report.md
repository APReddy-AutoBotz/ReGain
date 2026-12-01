# T14 kernel trace

**PASS** on the clean-reproduced P1 production binary `b89e767dbaeabfc7`, source revision `7e3f5db`. The owner signed in at the local root console and armed a four-second capture. The restricted C simulation used the ordinary SSH session, stopped its own policy before cycle 41, and completed 1,040 solver steps. Cycles 1–40 were approved normally. Cycles 41–260 received fresh guard-owned approvals. This run is excluded from the timing study. [Native trial](capture-01/trial.json)

The root console ran `tracelogger -s 4 -S 12M -F2 -f /tmp/regain-t14-dec01a/capture.kev`. The logger was QNXOS_805_B132 on QNX 8.0.0. It exited 0 and produced 4,548,976 bytes. The decoded first-to-last event interval was 4.006871 seconds using the clock rate in the header. The host SDK command `traceprinter -f evidence/p1/20261201-trace/capture-01/capture.kev` exited 0. Traceprinter and traceparser both reported version 1.02. [Binary capture](capture-01/capture.kev) · [Capture digest](capture-01/capture.json) · [Decoder digest, clock rate and line ranges](capture-01/decode.json)

| Decoder lines | Observed event |
|---|---|
| 1849–1865 | The executable path identifies the supervisor (PID 10461214) and its two children. The cycle markers identify policy PID 10469407 and ingress PID 10469408. |
| 13359–13367 | Ingress sends a message, the supervisor receives it with receive ID 3, marks registration for cycle 40, and arms the deadline timer. |
| 13496–13514 | The policy sends its proposal. The supervisor receives it, replies to the waiting ingress on receive ID 3 and records delivery of status 2, APPROVED. |
| 15363–15366 and 15994 | The supervisor receives the disconnect pulse, enters DEGRADED with reason 8 (policy disconnection), and delivers status 5, DEGRADED_APPROVED, for cycle 41. |
| 19084–19089 | The supervisor receives its deadline timer pulse after cycle 44. At delivery there is no pending observation. The earlier disconnect caused the transition. |

The excerpt contains selected decoder lines with their original cycle counters. The complete binary can be decoded independently. [Readable excerpt](capture-01/excerpt.txt) · [Capture and reproduction steps](../../../docs/p1-reproduction.md)
