# G0 replay of the frozen synthetic observation

This adapter accepts one exact, canonical v1 observation per process. The build embeds its trusted payload and identity directly from the repository fixture. The peer requires the correct four-byte big-endian length, the complete matching payload, and EOF. It computes CRC-32 from the received bytes after comparing them to the fixture. It returns the matched session, sequence, opaque host clock token, byte count, checksum and a processing interval from its own monotonic clock. The response type is REPLAY_RESULT and the mode is HOST-REPLAY. [Target source](replay.c) Â· [Host verifier](../../protocol/replay.py) Â· [Fixture](../../protocol/fixtures/observation-v1.json)

## Prepare and build

In the licensed Linux SDK shell, from the repository root, select the installed x86_64 C target and generate the header before compiling. The embedded fixture can only change through a rebuild. The QNX 8.0 x86_64 build succeeded. Deployment and guest replay remain pending. [Build transcript](../../evidence/g0-a/20261128-wsl-qemu/cross-build.txt)

```sh
qcc --version
qcc -V
mkdir -p build/qnx
python3 -m protocol.replay header build/qnx/replay_fixture.h
qcc -V"${REGAIN_QCC_VARIANT:?select an installed x86_64 C target}" -std=c11 -D_QNX_SOURCE -O2 -Wall -Wextra -Ibuild/qnx -o build/qnx/regain-replay controller/qnx/replay.c
file build/qnx/regain-replay
```

In the approved private VM environment, deploy that executable to the authenticated guest user's SSH starting directory under the name `regain-replay`. Verify the guest identity and its private IP or loopback-only forward from the console. Obtain the guest's Ed25519 **public** host key from the console or verify its fingerprint there. Keep a local, target-specific known_hosts file with exactly one entry, in the form `ADDRESS ssh-ed25519 BASE64_PUBLIC_KEY` for port 22 or `[ADDRESS]:PORT ssh-ed25519 BASE64_PUBLIC_KEY` for a forwarded port. The tool disables SSH configuration-file overrides, agent forwarding, port forwarding and interactive prompts, and requires the pinned key to match. Authentication uses the operator's already configured SSH identity.

## Run and interpret

On the host, fill in the verified target values in a private shell and run:

```sh
python3 -m protocol.replay run --address "$REGAIN_GUEST_IPV4" --port "$REGAIN_SSH_PORT" --user "$REGAIN_GUEST_USER" --known-hosts "$REGAIN_LOCAL_PIN" --timeout-s 10
```

The host independently verifies the response fields, exact checksum of the bytes it sent, identity, length, peer exit and its own deadline. Additional fields, including any proposed command, cause rejection. The one-shot guest alarm is 15 s. Host elapsed time includes SSH startup and process exit. Peer compute time covers byte comparison and checksum after all request bytes and EOF arrive. The counters belong to separate clocks. Standard error and authentication information stay local.

The standalone native message-passing probe supplies separate T01 evidence. This SSH exchange covers the golden-fixture leg of T01 once a QNX-target run is observed. Parsing a changing live observation, native supervisor approval, command application, and closed-loop physics require separate G2 integration. [Native IPC probe](ipc-smoke.md)

## Host verification on November 28, 2026

Python 3.12.9 encoded the fixture as 556 body bytes with CRC-32 `3fb6774c` and SHA-256 `749142f5a89eec81de393f597040e85c1dd083e8c5b180df7f74ae0af20f1241`. Both header generation and `python -m unittest -v protocol.test_replay` exited 0. Five HOST-ONLY tests exercised the response verifier, private endpoint and pin file checks, a local subprocess fixture, and deadlines. The `-G` local configuration display in OpenSSH for Windows 9.5p2 confirmed strict checking, Ed25519, batch mode, no forwarding and the exclusive pin file (exit 0). Clang 19.0.1 syntax-checked the C source against the Android NDK POSIX headers under the explicit host-test build mode (exit 0). The subsequent SDP cross-build succeeded. Guest execution and an actual SSH replay remain NOT RUN. [Host tests](../../protocol/test_replay.py) Â· [OpenSSH command options](https://man.openbsd.org/ssh) Â· [Host key checking](https://man.openbsd.org/ssh_config)


## November 29 native replay

The QNX process returned the exact fixture checksum, byte count, sequence and opaque host token through the existing owner-authenticated SSH connection. The guest reported 11,535 ns for the fixture comparison and checksum. The Windows measurement of 1.156 s includes WSL launch, SSH channel setup and guest process exit. [Recorded reply](../../evidence/g0-a/20261129-native-ssh-replay-02/stdout.json) · [Commands and authenticated session setup](../../docs/qnx8-api-ref.md)
