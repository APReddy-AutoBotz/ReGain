# Paced native controller results

Evidence collection **MEASURED**. All 10 ms scheduled deadlines met **FAIL**.

Each trial scheduled 260 releases. Guest and host times use independent clocks.

| Trial | Guest load | Sent | Approved | Late/failed attempts | Skipped | After STOP | Hard timeouts | First late / skipped / timeout slot | Load CPU |
|---:|---|---:|---:|---:|---:|---:|---:|---|---:|
| 1 | idle | 260 | 260 | 0 | 0 | 0 | 0 | — / — / — | 0.0% |
| 2 | below | 260 | 260 | 0 | 0 | 0 | 0 | — / — / — | 45.7% |
| 3 | same | 258 | 258 | 2 | 2 | 0 | 0 | 136 / 137 / — | 47.2% |
| 4 | same | 254 | 254 | 3 | 6 | 0 | 0 | 1 / 2 / — | 47.4% |
| 5 | below | 259 | 259 | 1 | 1 | 0 | 0 | 1 / 2 / — | 49.1% |
| 6 | idle | 260 | 260 | 0 | 0 | 0 | 0 | — / — / — | 0.0% |
| 7 | below | 258 | 258 | 2 | 2 | 0 | 0 | 185 / 186 / — | 44.1% |
| 8 | same | 245 | 245 | 10 | 15 | 0 | 0 | 1 / 2 / — | 45.5% |
| 9 | idle | 259 | 259 | 0 | 1 | 0 | 0 | — / 93 / — | 0.0% |

## Idle

NFR-02 **FAIL**.

779 attempted requests produced 3116 physics substeps. 779 requests have all four guest stage timings. 3 of 3 trials met load and affinity checks.

0 of 779 attempts missed their completion deadline. 1 of 780 observed slots lacked an on-time completion. 0 of 780 scheduled slots lacked a recorder outcome.

| Metric (ms) | Samples | p50 | p95 | p99 | Maximum |
|---|---:|---:|---:|---:|---:|
| release_lateness | 779 | 0.3966 | 0.6325 | 0.6958 | 0.7691 |
| host_validated_rtt | 779 | 1.5316 | 2.8487 | 4.0271 | 6.1452 |
| host_cycle_from_release | 779 | 2.7594 | 4.4171 | 6.8035 | 9.8529 |
| host_physics | 779 | 0.6507 | 1.1430 | 1.8515 | 2.7246 |
| guest_service | 779 | 0.0667 | 0.2508 | 0.3756 | 0.4649 |
| inter_attempt_release | 776 | 9.9937 | 10.3524 | 10.4956 | 20.0844 |
| release_spacing_error | 776 | 0.1451 | 0.4022 | 0.5117 | 0.5868 |
| guest_decode | 779 | 0.0162 | 0.0277 | 0.0536 | 0.1214 |
| guest_register_guard | 779 | 0.0001 | 0.0001 | 0.0002 | 0.0003 |
| guest_policy | 779 | 0.0005 | 0.0010 | 0.0014 | 0.0020 |
| guest_proposal_guard | 779 | 0.0001 | 0.0001 | 0.0001 | 0.0002 |

## Below

NFR-02 **FAIL**.

777 attempted requests produced 3108 physics substeps. 777 requests have all four guest stage timings. 3 of 3 trials met load and affinity checks.

3 of 777 attempts missed their completion deadline. 6 of 780 observed slots lacked an on-time completion. 0 of 780 scheduled slots lacked a recorder outcome.

| Metric (ms) | Samples | p50 | p95 | p99 | Maximum |
|---|---:|---:|---:|---:|---:|
| release_lateness | 777 | 0.4033 | 0.6440 | 0.7609 | 5.9344 |
| host_validated_rtt | 777 | 2.3410 | 4.3998 | 5.3487 | 11.3172 |
| host_cycle_from_release | 777 | 3.9239 | 6.9947 | 8.7769 | 16.8433 |
| host_physics | 777 | 0.9184 | 2.1376 | 2.6545 | 3.7619 |
| guest_service | 777 | 0.1698 | 0.6749 | 0.8674 | 1.7085 |
| inter_attempt_release | 774 | 10.0078 | 10.3957 | 10.4879 | 19.8199 |
| release_spacing_error | 774 | 0.1538 | 0.4219 | 0.6054 | 5.3693 |
| guest_decode | 777 | 0.0230 | 0.0423 | 0.1154 | 0.2450 |
| guest_register_guard | 777 | 0.0001 | 0.0002 | 0.0003 | 0.0004 |
| guest_policy | 777 | 0.0008 | 0.0017 | 0.0165 | 0.0260 |
| guest_proposal_guard | 777 | 0.0001 | 0.0002 | 0.0002 | 0.0563 |

## Same

NFR-02 **FAIL**.

757 attempted requests produced 3028 physics substeps. 757 requests have all four guest stage timings. 3 of 3 trials met load and affinity checks.

15 of 757 attempts missed their completion deadline. 38 of 780 observed slots lacked an on-time completion. 0 of 780 scheduled slots lacked a recorder outcome.

| Metric (ms) | Samples | p50 | p95 | p99 | Maximum |
|---|---:|---:|---:|---:|---:|
| release_lateness | 757 | 0.4128 | 0.6504 | 0.7142 | 3.9971 |
| host_validated_rtt | 757 | 3.1386 | 7.0035 | 8.0783 | 12.2474 |
| host_cycle_from_release | 757 | 4.9506 | 9.1408 | 11.2782 | 14.9189 |
| host_physics | 757 | 0.9256 | 2.1535 | 2.9640 | 4.3634 |
| guest_service | 757 | 0.4642 | 4.0058 | 4.6604 | 8.5441 |
| inter_attempt_release | 754 | 10.0174 | 10.4686 | 20.1494 | 20.3954 |
| release_spacing_error | 754 | 0.1677 | 0.4425 | 0.5762 | 3.6917 |
| guest_decode | 757 | 0.0233 | 0.0451 | 0.1330 | 0.2233 |
| guest_register_guard | 757 | 0.0001 | 0.0003 | 0.0004 | 0.0004 |
| guest_policy | 757 | 0.0008 | 0.0015 | 0.0025 | 0.1753 |
| guest_proposal_guard | 757 | 0.0001 | 0.0002 | 0.0002 | 0.0005 |

## T25 PASS

Guest service p99 measured 375629 ns idle and 867385 ns below. The 1 ms limit was met: True. The three-times-idle limit was met: True.

At priority 8 an executing round-robin burner can retain the CPU until it blocks or consumes its timeslice. A FIFO policy thread becoming ready at that same priority can therefore wait, while a ready priority-8 thread can preempt a priority-7 burner on their shared CPU. [QNX SDP 8 scheduling policies](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.sys_arch/topic/kernel_SchedulingAlgorithms.html) · [Round-robin scheduling](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.sys_arch/topic/kernel_Round_robin_scheduling.html)

Quantiles use the nearest rank. Recorded maxima apply to these sessions on this virtual target. The per-trial JSON records, original guest stderr and compressed slot files retain missing values, STOP reasons and approval decisions.
