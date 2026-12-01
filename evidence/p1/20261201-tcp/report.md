# Item 1 native TCP checkpoint

The owner approved the isolated QEMU forward and project guest restart. On the existing four-vCPU QSTI the host listener was `127.0.0.1:45223` and the QEMU user network used `restrict=on,ipv6=off`. Ingress binds the private QSTI interface at `10.0.2.15:45223`. SSH on 45222 retained its owner-verified Ed25519 pin. The startup secret travels over SSH stdin and the first length-prefixed TCP frame.

T23 **PASS**. `python -B -m experiments.tcp_acceptance evidence/p1/20261201-tcp/t23-01.jsonl` exited 0. The six cases returned zero decisions and took zero physics steps. Authentication and framing failures exited 1. The legitimate session exited 0 after rejecting a second connection or a competing listener. [Per-case stderr and exit codes](t23-01.jsonl)

Both build scripts and `python3 scripts/deploy-frozen-controllers.py --p1 --paced` exited 0. The guest verified production SHA-256 `b0d9e0e66ed6b01ec462672504e81141084894d50a270de9607c47ae03f70ed4` and timing SHA-256 `ee4eef08f8350d8c6497e96ba5fb3611d0f9319d5ee5cd4eb9f0e0e5c9455347`. The G3 binaries remain alongside them. The six-session timing protocol was committed before measurement at `18d42e0`. [Timing protocol](../../../experiments/paced-v2-protocol.md)
