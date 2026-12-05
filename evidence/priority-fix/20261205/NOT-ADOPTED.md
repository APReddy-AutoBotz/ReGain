# NOT-ADOPTED — privileged scheduling trial

**Step 1 failed on December 5, 2026 at 22:55 IST.** The paired supervisor requested FIFO 65 on the ordinary workbench launch path. QNX returned `EPERM` (1) from `pthread_setschedparam()`. The scheduler readback succeeded and reported assigned and effective priority 10. The native process exited 1 before forking ingress or either policy. The workbench recorded zero decisions and zero physics steps. [Native scheduler readback](candidate-native-stderr.txt) · [Workbench receipt and process exit](candidate-normal.json)

## Frozen release precondition — PASS

Both normal runs completed 260 approved intervals and 1,040 physics steps with native exit 0. The readbacks used each running executable’s digest-qualified name. For each process, `pidin -F '%a %e %b %p %U %W %Y'` supplied its PID, parent, thread, priority and UIDs. `pidin -p PID -F '%k'` supplied the priority ability. The argument lists identify the same sessions as the workbench receipts. The paired bind log identifies left as role 1 and right as role 2. [One-ankle readback](one-frozen-pidin.txt) · [One-ankle receipt](one-frozen-workbench.json) · [Paired readback](two-frozen-pidin.txt) · [Paired receipt](two-frozen-workbench.json) · [Role bindings](two-frozen-native-stderr.txt)

| Frozen policy | PID | Real UID | Effective UID | FIFO priority | Priority ability flags | Allowed in effective domain? |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| One-ankle | 36675616 | 1000 | 1000 | 8 | `R---` | No |
| Paired left | 36818976 | 1000 | 1000 | 8 | `R---` | No |
| Paired right | 36818977 | 1000 | 1000 | 8 | `R---` | No |

The `R` flag grants `PROCMGR_AID_PRIORITY` in the root domain. An effective UID of 1000 selects the non-root domain, whose `N` flag was absent for all three children. Both frozen supervisors and both ingress processes also had UID 1000 and `R---`. The guest used the default privileged threshold of 64. [QNX ability flag definitions](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/p/pidin.html) · [Guest boot arguments](../../least-privilege/20261205-priority-readback/guest-identity.txt) · [QNX priority range](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.prog/topic/overview_Priority_range.html)

## Candidate and commands

Trial branch `codex/priority-fix` started at `8b7636dda66d47a0f4cf5809fc2201e2d59a49e2` while [PR #29](https://github.com/APReddy-AutoBotz/ReGain/pull/29) was open. Both frozen launchers cap the supervisor’s requested priority at 10 and derive ingress and policy priorities from it. Setting a higher initial launch priority alone would still hit that cap. The trial used an isolated build tree with a supervisor request of 65, the existing ingress and dispatch offset of one, and a policy request of 8. The retained patch reproduces the two source edits. [Candidate source diff](candidate-priorities.diff) · [Frozen and candidate SHA-256 values](binary-sha256.json)

1. Sourced the licensed QNX SDP 8 environment and ran `sh scripts/build-qnx.sh` and `sh scripts/build-two-qnx.sh` (both exit 0). Recorded both production ELF digests. Only the paired candidate was staged on the guest.
2. Pinned the candidate ELF and source digests in the isolated trial manifests and updated the dependent manifest digests there. Ran the original `scripts/deploy-frozen-controllers.py --two` provisioner (exit 0). It verified and installed `regain-two-loop-51fcadfdc6bb77c1` under its own digest-qualified name.
3. Invoked the normal workbench entry point `WorkbenchRuns.start({"roles":"two-prosthesis"})` with the trial pins. It launched `protocol.two_guest` over the existing `qnxuser` SSH session. The observer retained the subprocess exit and native stderr. The workbench faulted before READY and the trial check exited 1. The kernel requires the priority ability for the requested level. [QNX scheduler contract](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/p/pthread_setschedparam.html)

## Gate disposition

| Gate | Result |
| --- | --- |
| 0 · Frozen policy UIDs and priority abilities | PASS for all three policies |
| 1 · Normal candidate readback of 65 / 64 / 8 / 8 | FAIL at supervisor startup |
| 2 · T37, policy-context FIFO 63, 64 and 65 return values and errno | NOT RUN for all three requests |
| 3 · Full T26 over SSH stdio | NOT RUN |
| 3 · Full T26 over TCP | NOT RUN |
| 3 · Paired SSH workbench block | NOT RUN, 0/20 slots attempted |
| 3 · Paced timing and descendant pinning | NOT RUN, no candidate timing comparison |
| 4 · Release promotion and README feature row | NOT ADOPTED, no row added |

The failed gate ended the trial. The release still selects the frozen binaries. The earlier policy-hardening trial remains in [draft PR #28](https://github.com/APReddy-AutoBotz/ReGain/pull/28).
