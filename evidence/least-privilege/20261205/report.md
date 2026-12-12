# Native policy ability gate

**PASS · December 5, 2026 IST.** On the project’s QNX 8.0.0 x86pc guest, the one-ankle worker and both workers in the two-ankle build ran with **zero process-manager abilities**. The test started with the empty set. All three children configured FIFO priority 8, attached to the supervisor, bound their identities, read jobs from their inherited pipes and received acknowledgements for their proposals. No smaller set exists. Separate runs exercised the replacement-child paths. [Native receipts](native-readback.json)

Branch `codex/least-privilege` starts at `02236d9f930856e605488cb393bb3df20f7989a4` on main. The tested controller commit is `c9b32a5ffcb4d22afe140662b4c18e189c9fb7f4`. The release workbench uses frozen executables. This checkpoint covers directly launched candidate executables in private guest storage. Release promotion is a separate decision.

## What the child enforces

The child calls `procmgr_ability(0, …)` before its scheduling setup, channel bind and readiness signal. The paired restart fixture applies the same restriction before its direct bind attempt. The call denies and locks both UID domains with the end-of-list operation. The supervisor owns the public channel. On this guest the policy can attach to that channel and use its connection with every ability denied. A deployment using a different channel security type needs its own native check. [QNX ability reference](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.security.system/topic/manual/abilities_reference.html)

QNX skips entries that are already locked when it applies the end-of-list operation. The child therefore reads its own ability table with `DCMD_PROC_ABILITIES` and checks every entry plus the default for future abilities. A failed call, an unreadable table, a surviving grant or a missing lock makes the child exit before it can bind. [Child implementation](../../../controller/qnx/policy_abilities.h) · [QNX ability operations](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/p/procmgr_ability.html) · [QNX ability readback](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.prog/topic/process_DCMD_PROC_ABILITIES.html)

## Observations

| Check | Native result |
| --- | --- |
| Independent process inspection | After READY and before dispatch, `pidin` showed `--L-` on all 86 named entries and `eol` for each policy. The complete supervisor and ingress tables matched their respective frozen controls. The measured FIFO priorities were 10, 9 and 8 for supervisor, ingress and policy. |
| Replay of four recorded observations | Each baseline/candidate pair produced identical decision fields apart from the two guest measurement timestamps. All four decisions were approved in each run, including both joints on the paired build. All four launchers exited 0. |
| Policy loss and replacement | With the existing degraded option enabled, both builds acknowledged the kill and restart fixtures. A fresh replacement PID could not take over. The affected leg stayed degraded after the restart request and the paired healthy leg still received policy approval. Both launchers exited 0. |
| Locked grant on entry | A disposable fixture locked its already-allowed public-channel ability and forked. The child correctly exited 1 during lockdown. The probe also tested a clean process. Re-requesting public-channel permission returned 0 on this guest, but the public channel operation itself failed with `EPERM` and a second table check passed. The complete probe exited 0 at UID 1000 and UID 0. |
| Live simulation | Each build and its frozen control ran a fresh native approval through the host gate into MuJoCo. The single-ankle command was −0.02 and the pair was (−0.02, −0.02). Each run took four solver substeps. Within each pair, the initial and final integration-state hashes matched exactly, as did the next physical observation. All four guest and transport exits were 0. |

The receipts contain binary SHA-256 values, per-PID ability tables, scheduling logs, decoded native frames, probe results and the live physics comparisons. The replay input comes from an earlier measured transfer. The live check used one new control interval per executable and a 10 s host allowance for the serial transport. These runs establish the privilege gate on this guest. The full matched-trial and timing suites were **NOT RUN** for this branch. [Receipts](native-readback.json) · [Recorded transfer input](../../v2/20261201-stage-d/matched/cycles.jsonl.gz) · [QNX pidin flags](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/p/pidin.html)

## Reproduce on the prepared target

From the checkout in the licensed Ubuntu SDK shell, the following builds exited 0. The launchers used GCC 12.2.0, `-Vgcc_ntox86_64_cxx -std=c++17 -D_QNX_SOURCE -O2 -Wall -Wextra -Werror`. Compare the guest SHA-256 for each executable with the receipt before running it. [Lock probe](lock-probe.cpp)

```sh
. ~/qnx800/qnxsdp-env.sh
sh scripts/build-qnx.sh
sh scripts/build-two-qnx.sh
q++ -Vgcc_ntox86_64_cxx -std=c++17 -D_QNX_SOURCE -O2 -Wall -Wextra -Werror \
    -I. evidence/least-privilege/20261205/lock-probe.cpp -o build/qnx/lock-probe
sha256sum build/qnx/regain-loop build/qnx/regain-two-loop
```

Create the bounded replay input in the host checkout. Copy it and the two candidate binaries into a fresh private directory accessible to the regular project account.

```python
import gzip
import json
from pathlib import Path
from protocol.observation import encode_observation

capture = "evidence/v2/20261201-stage-d/matched/cycles.jsonl.gz"
with gzip.open(capture, "rt") as rows:
    frames = [encode_observation(json.loads(next(rows))["observation"]) for _ in range(4)]
Path("build/qnx/four-frames.bin").write_bytes(b"".join(frames))
```

On the guest, run each binary from a fresh test directory as `qnxuser`. These were the native arguments for the recorded input.

```sh
./regain-loop two-q-right-to-left-0-1-L2 A 285 0.8 <four-frames.bin >one.frames
./regain-two-loop two-q-right-to-left-0-1-L2 L2 right-to-left 285 <four-frames.bin >two.frames
./lock-probe
```

To inspect live privileges, use a FIFO for stdin, hold its writer open through READY, and take the following snapshots before writing the frames and closing the writer. Use the launcher PID and its immediate children from the first command. Compare the tables with the two frozen executable digests in the receipt.

```sh
pidin -F '%a %e %p'
pidin -p "$pid" -F '%k'
```

For replacement checks, send observation 1, the kill fixture, observation 2, the restart fixture and observation 3. The single-ankle launcher used `fault-panel budget=50` and actions `kill` and `restart`. The paired launcher used `fault-panel degraded` and actions `kill-left` and `restart-left`. An initial single-ankle run omitted the opt-in budget and correctly returned STOP/DISCONNECTED with exit 1. An earlier non-root `on -A` attempt failed in the launcher before it reached the controller. The isolated fork probe supplied the inherited-lock evidence.
