# T16 native race acceptance criteria

These criteria were defined before execution. Each case runs the real application supervisor and native QNX IPC in three disposable child processes. The service is compiled with `REGAIN_T16_PROBE` to count terminal decisions and observe native timer and reply boundaries. Test-only rendezvous points order two otherwise nondeterministic events. The production build excludes them. All times use the guest monotonic clock.

| Case | Required observation |
|---|---|
| `deadline-before` | Cancel scheduled 100 ms before the 500 ms cutoff. A single zero-command STOP/CANCELED is delivered before the cutoff. |
| `deadline-at` | Cancel scheduled at the absolute cutoff. A single zero-command STOP/TIMEOUT is delivered at or after the cutoff. The obsolete cancel obtains no usable result. |
| `late-proposal` | Policy waits past the registered deadline. Its proposal fails and ingress receives exactly one zero-command STOP/TIMEOUT. |
| `policy-crash` | The dispatched policy exits abruptly with test status 42. Ingress receives exactly one STOP/DISCONNECTED. The launcher reaps the specific child and checks its status. |
| `race-hang` | The dispatched, connected policy omits its proposal. Ingress receives exactly one STOP/TIMEOUT at or after its deadline. |
| `stale-timer` | A persistent collector sends two registered observations. While the second is registered, the service pauses rearming long enough for the previously armed one-shot to expire. The QNX timer pulse must be received before the second deadline while sequence 2 is pending. Both sequences get exactly one approved command. |
| `failed-delivery` | After the guard decides to approve, the service lets the test-owned ingress exit and waits for the launcher to reap it before its ordinary native terminal reply. Exactly one MsgReply attempt returns ESRCH. The old policy connection must reject another proposal. |
| `fresh-reuse` | In a separate generation-2 session, the policy first proposes generation 1 and must receive ESTALE. One eligible generation-2 proposal for numeric sequence 1 then gets exactly one delivered approval. |

Counts distinguish logical decisions, delivery attempts, delivery errors and client-visible outcomes. A late send to a closed channel may fail with EBADF or ESRCH; a message received while the service is closing may get ECANCELED. These errors convey no command. No claim about exact reuse of a kernel receive ID, scheduler load, kernel faults or hardware follows from the suite.

## Second failed-delivery fixture

The first target run passed seven cases. In `failed-delivery`, the service's test barrier required the ingress to be reaped before the service could reply. The ingress called exit while its collector was still REPLY-blocked. The service barrier expired first. Its audit recorded one logical decision and zero native delivery attempts. That trial failed. [Original raw suite](suite-01.txt)

Before retest, substitute a documented shutdown event with an unambiguous completion point. After the guard's decision, the test supervisor closes its own disposable channel with ChannelDestroy and records its return value. The normal terminal MsgReply then must fail with ESRCH. Ingress and policy must each observe a failed send and an empty reply. Resending on the former channel must fail. The counts still require one logical decision, one genuine failed native reply attempt, and zero additional decisions. The new-generation test still proves an independently registered sequence 1 can be approved. [Channel destruction](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/c/channeldestroy.html) · [Native reply failures](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/m/msgreply.html)
