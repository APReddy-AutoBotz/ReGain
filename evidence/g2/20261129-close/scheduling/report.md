# Native QNX scheduling and watchdog under measured CPU load

The final native supervisor fixture passed 48 of 48 prespecified cases. In the loaded trials, the additional runnable process consumed 48.52–56.10% of the vCPU over the ingress registration-to-reply interval. All fixture roles and the worker verified an affinity mask of 1 on the four-vCPU QNX guest. Each row below pools the two channel modes and two sender arrangements, with three repeats per cell. [Frozen fixture and criteria](predeclared.md) · [All guest measurements](matrix-02/stdout.txt) · [Per-cell samples](matrix-02/summary.json)

| Background worker | Case | Trials passed | Guest service, median (range) ms | Worker CPU during ingress window |
|---|---|---:|---:|---:|
| Absent | Delayed proposal | 12/12 | 32.93 (31.51–35.29) | No worker |
| Absent | Withheld proposal | 12/12 | 251.07 (250.26–254.29) | No worker |
| Enabled | Delayed proposal | 12/12 | 33.04 (32.34–34.94) | 48.52–56.10% |
| Enabled | Withheld proposal | 12/12 | 252.58 (250.34–253.81) | 50.34–53.72% |

With a configured server priority of 8, the inherited channel followed a higher ingress/policy pair at effective priorities 10 and 9, and a lower pair at 7 and 6. The fixed channel retained 8 for both arrangements. The withheld policy stayed connected while the supervisor's independent deadline returned STOP with zero control. The approval cases included a deliberate 30 ms policy delay. Service durations use guest CLOCK_MONOTONIC. The load percentage uses the worker's own thread CPU clock sampled over a wall interval and includes no estimate of other guest load. These maxima describe the sampled VM runs. [Raw trial rows](matrix-02/stdout.txt) · [Guest output receipt](matrix-02/stderr.txt)

## Production runtime

On the separately deployed production controller, QNX accepted SCHED_FIFO for the supervisor at 10, ingress and dispatch at 9, and policy at 8. Readback showed matching assigned and effective levels, with zero configuration errors. The fixed channel maintained effective supervisor priority 10 at its decision. A framed synthetic observation produced READY followed by APPROVED at -0.02; the native process exited 0. The role probe uses a fixture and advances zero simulator steps. [Native role diagnostics](production-01/stderr.txt) · [Decoded native frames](production-01/frames.json) · [Production cross-build](production-build.json)

## Reproduction

The final matrix ran on `codex/g2-integration` at base revision `39e93022349234a84391865c1a9049ff85f5f06c` with the source hashes in its manifest. The final fixture SHA-256 is `bea7f6c65e75a6c1afdbbfda03ea60f953b95bd051dcc88f29f3d34c499637f0`. The production ELF SHA-256 is `c0a5088076e39a016bdadc2d85f288b972ef19015367a20748d030421c3353c3`. Both used the default production supervisor and guard; the fixture configured the sender relationships separately from the production hierarchy. The guest checked SHA-256 and exact length before publishing each immutable executable. [Fixture compilation](fixture-build.json) · [Final fixture receipt](upload-probe-02/stdout.txt) · [Production receipt](upload-production-01/stdout.txt) · [Matrix command and hashes](matrix-02/manifest.json)

The first smoke and matrix also completed. The original fixture passed 48/48. After the supervisor's channel-cleanup source changed in the parallel fault tests, we linked the final default service and repeated precisely the same frozen cases. Both builds and both raw data sets are retained independently. [Initial smoke](smoke-01/stdout.txt) · [Original matrix](matrix-01/stdout.txt) · [Final smoke](smoke-02/stdout.txt)
