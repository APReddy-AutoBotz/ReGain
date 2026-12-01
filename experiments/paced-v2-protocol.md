# T09 direct TCP comparison

The sole experimental change from [paced v1](paced-protocol.md) is the transport of the v1 observation and reply frames. SSH launches the same instrumented controller. A single authenticated loopback TCP connection carries all timed frames with TCP_NODELAY enabled at both ends.

Use [the frozen settings](paced-v2.json) and all v1 release, skip, load qualification, four-substep, timeout, clock and nearest-rank rules. The six sessions use idle, loaded, loaded, idle, idle, loaded order with 260 scheduled slots each. Retain every slot including stopped and skipped slots. Exclude tracing and fault injection. Run the matrix once. Report any incomplete session.

Compare v1 and v2 host validated round-trip p50, p95, p99 and maximum by condition with sample counts. Compare on-time completions against 780 scheduled slots per condition. NFR-02 passes only if every scheduled slot completes its fourth substep on time. Treat a lower median validated round trip in both conditions as an improvement. Report mixed or null outcomes and end the transport study with this comparison.
