# T25 and end-to-end timing

**T25 PASS.** Guest-service p99 under lower-priority load was 0.867385 ms, below the 1.0 ms limit and 2.31 times the 0.375629 ms idle p99. The same-priority condition measured 4.660392 ms. All nine sessions qualified. The six burners ran at their requested effective priorities on guest CPU mask 1 and used 44.1–49.1% of one CPU over their respective frame spans. All 2,313 attempted requests had a validated decision and all four guest stage timings. There were zero hard timeouts. [All trial and stage distributions](paced-01/report.md) · [Preregistered protocol](../../../experiments/paced-v3-protocol.md)

| Condition | On time / scheduled | Late attempts | Skipped slots | NFR-02 |
|---|---:|---:|---:|---|
| Idle | 779 / 780 | 0 | 1 | FAIL |
| Burner below policy, priority 7 | 774 / 780 | 3 | 3 | FAIL |
| Burner equal to policy, priority 8 | 742 / 780 | 15 | 23 | FAIL |

The fixed 10 ms end-to-end rule counts every scheduled slot. The guest-service criterion times only the interval from registration to the decision inside QNX. Results describe one virtual target and host configuration. [Raw slot and trial manifest](paced-01/manifest.json)

The release and load protocol was committed at `c998ede` before measurement. On source revision `75d6b13`, `python -B -m experiments.paced_native evidence/p1-1/20261201-preemption/paced-01 --v3` exited 0. Independent readback verified the nine trial-result digests, load order and qualification, and recomputed per-condition p99 and on-time totals from per-slot timestamps. The measurement manifest hashes exact working bytes. Two JSON inputs used CRLF on Windows and LF in Git. Their content is identical after line-ending normalization. [Readback and byte hashes](readback.json)
