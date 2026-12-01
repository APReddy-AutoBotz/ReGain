# T16 native supervisor races

The QNX 8 x86-64 target ran each case in a separate launcher with trusted ingress, policy and supervisor children. The service used its normal gate, monotonic timer, QNX IPC and terminal reply path. The instrumented build recorded a logical outcome before terminal delivery and the actual result after the native reply returned. The stale-timer case also delayed rearming to expose the prior real timer pulse. The delivery-loss fixture deliberately selected a shutdown order. Both synchronizations are compiled out of the operational service. [Predeclared criteria and fixture correction](criteria.md)

The first suite exited 1 with seven passing cases. The failed `failed-delivery` fixture required reap before reply and its own barrier expired. Its audit recorded one decision and zero attempts. [Verified deployment](upload-01.txt) · [Raw first suite](suite-01.txt) · [First suite exit and stdout digest](suite-01-integrity.txt)

## Revised native suite

The revised suite passed all eight cases and exited 0. It recorded nine registered observations. Each produced one logical terminal outcome and exactly one native terminal reply attempt. Eight replies reached the registered ingress, and one failed during deliberate channel shutdown. [Verified revised deployment](upload-02.txt) · [Complete raw output](suite-02.txt) · [Exit and stdout digest](suite-02-integrity.txt)

| Guest case | Measured result |
|---|---|
| `deadline-before` | One STOP/CANCELED before the cutoff. The cancel sender received its STOP acknowledgement. |
| `deadline-at` | Ingress received one STOP/TIMEOUT. The cancellation scheduled for the cutoff reached the send call after the deadline and failed with EBADF (9). |
| `late-proposal` | The timeout settled before the delayed proposal. The proposal failed with EBADF and returned an empty reply. |
| `policy-crash` | The dispatched policy exited with status 42. Ingress received one STOP/DISCONNECTED and the supervisor exited with the expected ENOTCONN (257). |
| `race-hang` | The connected policy withheld its proposal. The timer delivered one zero-command STOP/TIMEOUT. |
| `stale-timer` | The same collector TID (2) registered both sequences. The old pulse was processed 10.831436 ms after the prior deadline and 289.797112 ms before the new one. Each sequence received one approval for 0.01. |
| `failed-delivery` | The supervisor closed its channel between settlement and reply. Its one native reply attempt failed with ESRCH (3). Both registered ingress and policy obtained error 3 and empty replies. A sequence-2 proposal on the former channel returned EBADF (9) and produced zero decisions. |
| `fresh-reuse` | In a fresh generation-2 session, the generation-1 proposal received ESTALE (122). A matching generation-2 proposal for sequence 1 received one approval. |

The stale-timer result shows reuse of an actual sender thread for consecutive requests. Fresh-session reuse covers the same numeric sequence under a new generation and new peer processes. These trials establish per-request terminal counts under the recorded lifecycle orderings. Other system schedules and host physics outcomes have separate evidence.

## Same-binary repeat

A second run of ELF `bec75fd57bb82a02932ad6b1ea2636e7fb3437930c1a4eaf42ed76fb1a0db9bd` also passed all eight cases and exited 0. The 16 per-sequence audit rows matched the first successful run exactly, including logical status and reason, decision count, delivery-attempt count, reply errno and sender TID. Each run had nine decisions and nine attempts across eight cases. The failed-delivery case again produced exactly one ESRCH and no command. The repeat's verified raw stdout was 7,861 bytes with SHA-256 `ee3809ea6999234f7a885fa4609af104b7ac4054af78f8c6e091ee603d4639fb`. [Repeat raw output](suite-03.txt) · [Repeat exit and stdout digest](suite-03-integrity.txt)

The deadline cancel sender received EBADF (9) in the first successful run and ECANCELED (47) in the repeat. Both outcomes were permitted by the predeclared criteria. The held ingress request received a single STOP/TIMEOUT in both. In the repeat, the stale timer pulse arrived 11.890728 ms after the old deadline and 289.294025 ms before the new one. All timestamps and PIDs are retained in each raw capture.

## Reproduction

Build in Ubuntu against the licensed QNX SDK from the repository root. Both attempts used branch `codex/g2-integration`, checkout `1f00f297d5b1283409d583529dc69a5f9d32bf7a`, plus the probe, service and test-only header. The frozen guard SHA-256 was `47d1c759ca99005ea683f24b96a9d329889fa3d4df82725af1157536c9a26eca`.

```sh
. ~/qnx800/qnxsdp-env.sh
q++ -Vgcc_ntox86_64_cxx -std=c++17 -D_QNX_SOURCE -DREGAIN_T16_PROBE -Wall -Wextra -Werror -O2 \
  controller/qnx/supervisor_probe.cpp controller/qnx/supervisor_service.cpp controller/supervision/guard.cpp -o build/qnx/g2-races
python3 -B scripts/qnx-guest-probe.py --runtime qsti-20261128-a upload build/qnx/g2-races
python3 -B scripts/qnx-guest-probe.py --runtime qsti-20261128-a --seconds 120 run build/qnx/g2-races suite
```

| SHA-256 | First build | Revised build |
|---|---|---|
| ELF | `934bcd7ded6c43580cb092556f40683abd73d74b110482dbdaf01ff2e545e627` | `bec75fd57bb82a02932ad6b1ea2636e7fb3437930c1a4eaf42ed76fb1a0db9bd` |
| supervisor_probe.cpp | `f5a35fda00e4c839fe924a9ed1ad8bd8f4666b69830052e6c537b710580a75d4` | `7af5df5f7ca51c7953fbf0d2266cb90d75966f89792841bbbf8102c853dea4df` |
| supervisor_service.cpp | `454e27c91f1855deba49f7b08ffac4ef3bc6d7f4d57d6fd4fd0dd3f88c86f8a9` | `cfabc672f77e545b990c78a8db8b1b3647395a0a5ce6ba326278e19a4e342aeb` |
| supervisor_race_hooks.h | `fa18dd41d28d0de87d0f8a8b11191a73e833d2532e504ef0d1798e8fce761b97` | `8632fe3819d308dd4a46939af142781178b1fb215d2733c935206f5810742f78` |

Both instrumented cross-builds exited 0. A separate final cross-build with the same flags except `-DREGAIN_T16_PROBE` exited 0. Its ELF digest was `d4e1946704631004f811bb7bd3750467a793679b123422244e640eb8d2398b2e`, and its demangled symbol table contained no `regain::qnx::race::` symbols. All ELF files remain local. The 500 ms deadline and measured intervals belong to this guest fixture.
