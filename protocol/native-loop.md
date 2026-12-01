# Guest decision session and one-interval causality probe

The host launches `./regain-loop SESSION ARM WEIGHT_N ENVELOPE_FRACTION` over the authenticated local QNX connection used for G0 replay. The WSL control-session route runs the deployed binary in the guest temporary directory. The guest receives the accepted v1 observation. Requests and replies use a four-byte unsigned, big-endian body length followed by UTF-8 JSON. Maximum request body is 16 KiB; maximum reply body is 2,048 bytes. Each remote process starts at generation 1 with an immutable arm and envelope. Each new run uses a fresh session.

Before the first observation, the guest returns `{"type":"READY","version":1,"generation":1,"session_id":"example","arm":"A"}`, substituting the actual session and arm. After each observation it sends exactly one decision with these fields. The values below illustrate encoding only.

```json
{"type":"DECISION","version":1,"generation":1,"session_id":"example","seq":1,"host_sent_monotonic_ns":"9007199254740993","status":"APPROVED","ankle_ctrl":0.01,"phase":"UNREPORTED","reason":"OK","received_ns":"17","decided_ns":"31"}
```

The host checks the private endpoint and its pinned Ed25519 key, session, sequence, generation, opaque clock token, field types, lengths, command bounds and slew. The three timestamps are canonical decimal uint64 strings. Guest monotonic timestamps must be ordered. STOP and REJECTED require a null command. A separate simulation-side wait covers pipe reads and writes. A late frame, invalid approval, stream failure or expired wait stops that run. The host never computes a substitute command. [Host adapter](native_loop.py) Â· [SSH pin setup](../controller/qnx/replay.md)

For T03, deploy the verified native executable as `./regain-loop` in the guest SSH account's starting directory. Use the private endpoint and key pin already checked against the guest console. From the repository root with the pinned MuJoCo environment:

```text
python -m experiments.native_authority NEW_OUTPUT_DIRECTORY --address GUEST_PRIVATE_IPV4 --port SSH_PORT --user GUEST_USER --known-hosts LOCAL_PIN_FILE
```

An optional `--identity LOCAL_SSH_IDENTITY` chooses a locally held SSH identity. The command writes observations, decisions, same-clock intervals and outcomes to `result.json`. Guest build, provenance and OS identity must be captured independently for native evidence. This probe conditions the free-pitch Walker using the accepted zero-input G1 procedure, then restores the exact full state for two new native sessions (A and passive). Each approved decision advances four 2.5 ms physics substeps. Success requires two different approved commands, matched initial hashes, exact step counts, and absolute next left-ankle differences above 1eâˆ’10 rad and 1eâˆ’6 rad/s. It measures local host-to-approval time separately from guest receipt-to-decision time. These are two samples in lockstep mode.

Run `python -m unittest -v protocol.test_native_loop` for the HOST-ONLY framing, disconnect, deadline, stale identity, decision validation and Walker probe tests. These tests use explicit local subprocess fixtures. [Tests](test_native_loop.py) Â· [Causality probe](../experiments/native_authority.py)
