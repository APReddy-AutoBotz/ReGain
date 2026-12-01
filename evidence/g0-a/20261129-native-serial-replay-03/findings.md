# Live private serial attempts

| Probe | Outcome | Observation |
| --- | --- | --- |
| [Replay 01](../20261129-native-serial-replay-01/manifest.json) | FAIL, exit 1 | The raw binary exchange reached its 30 s host limit. It returned no verified fixture reply. This attempt did not record intermediate serial milestones. |
| [Replay 02](../20261129-native-serial-replay-02/manifest.json) | FAIL, exit 1 | WSL received the local fixture. Its bounded shell handshake timed out. |
| [Replay 03](manifest.json) | FAIL, exit 1 | The printable transport timed out waiting for the authenticated serial shell before it could launch a guest program. |
| [T03 serial](../../g2/20261129-native-serial-t03-01/result.json) | FAIL, exit 1 | Arm A stopped while waiting for READY. Physics advanced zero steps. The runner stopped before the passive arm. |

The QEMU monitor reported the guest running and its serial frontend open. Empty lines, spaced XON and interrupt, and an attempted terminal restoration returned zero bytes. The available evidence does not identify which part of the initial raw exchange stalled. Each directory retains its command, tracked source revision, working file digests, stderr and exit code.

The replacement sends printable commands through the deployment shell helper. It atomically publishes an observation after checking the decoded byte count and SHA-256 on the peer. The native reader produces its own READY before the host publishes the observation. The adapter reads the peer's native binary response file and exit status before forwarding a decision. These behaviors passed Linux pseudo-terminal tests with explicitly host-only peers. [Regression transcript](../../g2/20261129-native-serial-t03-01/host-only-tests.txt)
