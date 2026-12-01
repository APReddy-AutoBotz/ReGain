# Item 1 native TCP checkpoint

The owner approved the isolated QEMU forward and project guest restart. On the existing four-vCPU QSTI the host listener was `127.0.0.1:45223` and the QEMU user network used `restrict=on,ipv6=off`. Ingress binds the private QSTI interface at `10.0.2.15:45223`. SSH on 45222 retained its owner-verified Ed25519 pin. The startup secret travels over SSH stdin and the first length-prefixed TCP frame.

T23 **PASS**. `python -B -m experiments.tcp_acceptance evidence/p1/20261201-tcp/t23-01.jsonl` exited 0. The six cases returned zero decisions and took zero physics steps. Authentication and framing failures exited 1. The legitimate session exited 0 after rejecting a second connection or a competing listener. [Per-case stderr and exit codes](t23-01.jsonl)

Both build scripts and `python3 scripts/deploy-frozen-controllers.py --p1 --paced` exited 0. The guest verified production SHA-256 `b0d9e0e66ed6b01ec462672504e81141084894d50a270de9607c47ae03f70ed4` and timing SHA-256 `ee4eef08f8350d8c6497e96ba5fb3611d0f9319d5ee5cd4eb9f0e0e5c9455347`. The G3 binaries remain alongside them. The six-session timing protocol was committed before measurement at `18d42e0`. [Timing protocol](../../../experiments/paced-v2-protocol.md)

T09 measurement coverage **PASS**. NFR-02 **FAIL** on both transports. The v2 runner at `7f37399` exited 0 and accounted for all 1,560 scheduled slots with zero hard timeouts. Host validated round-trip figures are in milliseconds. Tracing was off. [All v2 slots and stage measurements](paced-01/report.md) · [Original v1 results](../../g3/20261129-native/paced/report.md)

| Condition | Transport | RTT samples | p50 | p95 | p99 | Maximum | On time / scheduled |
|---|---|---:|---:|---:|---:|---:|---:|
| Idle | SSH stdio | 749 | 4.4178 | 5.9265 | 7.7499 | 16.3087 | 724 / 780 |
| Idle | TCP | 762 | 1.5695 | 2.8509 | 3.8095 | 4.3384 | 754 / 780 |
| Loaded | SSH stdio | 645 | 4.9155 | 8.4410 | 9.9902 | 13.1170 | 525 / 780 |
| Loaded | TCP | 645 | 2.2407 | 5.7606 | 6.6426 | 7.9872 | 527 / 780 |

T22 TCP command comparison and independent physics readback **PASS**. The first attempt had an unavailable guest and zero native approvals. The second ran on retained revision `7f37399` with `scripts/run-p1-checkpoint.py DESTINATION --transport tcp` and exited 0. All 35,200 command bit patterns matched across ten conditioning and 120 scored sessions. Independent replay verified every observation, 140,800 substeps and 130 final states. [Failed attempt](matched-01/partial-inventory.json) · [Complete comparison and readback](matched-02/equivalence.json)

The **whole T22 gate at this historical revision is FAIL**. With both Windows test DLLs rebuilt, `python -B -m unittest discover -v` exited 1. Four workbench tests failed because its startup still selected the original G3 source freeze after the native ingress changed. A host-only workbench probe returned `QNX startup failed before READY. frozen source digest changed: controller/qnx/native_loop.cpp`. The later P1 workbench selects its separate freeze. It passed the full 71-test suite and clean-clone native browser transfers. [Historical host regression](host-regression.txt) · [Later clean-clone results](../20261201-closeout/report.md)
