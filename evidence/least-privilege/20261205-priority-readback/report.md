# Frozen workbench priority readback

On December 5, 2026, the release workbench ran a normal two-ankle X2 transfer over SSH stdio on QNX 8.0.0 x86pc. It used the restricted right-to-left configuration, zero velocity offset and ordinary approvals throughout. The paired executable’s guest SHA-256 matched the [release manifest](../../../experiments/two-native-v1.json) and the run receipt. [Guest identity and digest](guest-identity.txt) · [Workbench receipt](workbench.json)

| Role | PID | TID | Scheduling policy | Priority | CPU runmask | Eligible CPUs |
| --- | ---: | ---: | --- | ---: | --- | --- |
| Supervisor | 36495390 | 1 | SCHED_FIFO | 10 | `0x0000000f` | 0–3 |
| Ingress | 36503586 | 1 | SCHED_FIFO | 9 | `0x0000000f` | 0–3 |
| Left policy | 36503584 | 1 | SCHED_FIFO | 8 | `0x0000000f` | 0–3 |
| Right policy | 36503585 | 1 | SCHED_FIFO | 8 | `0x0000000f` | 0–3 |

**Conclusion (b).** The kernel boot arguments use the default privileged threshold of 64. Both trusted threads are in the unprivileged band. An unprivileged policy can request FIFO 9 to match ingress, 10 to match the supervisor, or 11 to outrank both. Both policies can run on every CPU available to the supervisor. The mask measures eligibility. This run observed both policies at 8. [Guest boot arguments](guest-identity.txt) · [QNX priority range](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.prog/topic/overview_Priority_range.html)

## Capture and checks

1. Started the release workbench from `codex/priority-readback` at main commit `02236d9f930856e605488cb393bb3df20f7989a4` using `python -B -m studio.server --no-browser --port 18765`. Posted `{"roles":"two-prosthesis"}` to `/api/start`. The session was `studio-two-a489ec8672f34fefa0f85fc224a274a3`.
2. Used the session’s native bind log to identify ingress (role 0), left (1) and right (2). Read the ingress PPID to identify the supervisor and cross-checked that all three children had that parent. The supervisor’s argument list contains the same workbench session ID and frozen executable path. [Native role log](native-stderr.txt) · [Role assignment](../../../controller/qnx/two_service.cpp#L138)
3. As `qnxuser`, read each live thread with `pidin -p PID -F '%a %e %b %p %i'` and the supervisor with `pidin -p PID arguments` over the existing SSH session. The priority suffix `f` means FIFO. The table uses the current runmask. The native log also records the assigned and effective priorities. Workbench snapshots bracketed these reads at 4 and 216 physics steps, both in the running state. The four reads were sequential. [Guest output](guest-readback.txt) · [QNX pidin fields](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/p/pidin.html)
4. The readback exited 0. The workbench completed **260/260** approved intervals and **1,040** physics steps with native channel exit 0. A separate read from the authenticated guest console verified the kernel arguments and paired binary digest (exit 0). The console excerpt omits the prompt and command-completion marker. The saved text normalizes line endings and trailing whitespace. [Workbench receipt](workbench.json) · [Guest console excerpt](guest-identity.txt)

**Disposition.** Frozen release readback PASS. Candidate T36 FAIL on the earlier 8→9 probe. Full candidate equivalence, workbench and timing gates remain NOT RUN. The proposed scheduling separation and revised test are documented for a future trial. [Verification record](../../../docs/07-verification-and-evidence.md#least-privilege-trial-not-adopted) · [Trial disposition at ed08517](https://github.com/APReddy-AutoBotz/ReGain/blob/ed08517918606376ee547ddbde7d4814cfe99190/evidence/least-privilege/20261205-t36/NOT-ADOPTED.md)
