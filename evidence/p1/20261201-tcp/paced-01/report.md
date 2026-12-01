# Paced native controller results

Evidence collection **MEASURED**. All 10 ms scheduled deadlines met **FAIL**.

Each trial scheduled 260 releases. Guest and host times use independent clocks.

| Trial | Guest load | Sent | Approved | Late/failed attempts | Skipped | After STOP | Hard timeouts | First late / skipped / timeout slot | Load CPU |
|---:|---|---:|---:|---:|---:|---:|---:|---|---:|
| 1 | idle | 259 | 259 | 0 | 1 | 0 | 0 | — / 200 / — | 0.0% |
| 2 | loaded | 234 | 234 | 24 | 26 | 0 | 0 | 114 / 115 / — | 51.3% |
| 3 | loaded | 198 | 198 | 52 | 62 | 0 | 0 | 58 / 59 / — | 51.2% |
| 4 | idle | 250 | 250 | 6 | 10 | 0 | 0 | 42 / 43 / — | 0.0% |
| 5 | idle | 253 | 253 | 2 | 7 | 0 | 0 | 138 / 80 / — | 0.0% |
| 6 | loaded | 213 | 213 | 42 | 47 | 0 | 0 | 73 / 74 / — | 50.2% |

## Idle

762 attempted requests produced 3048 physics substeps. 762 requests have all four guest stage timings. 3 of 3 trials met load and affinity checks.

8 of 762 attempts missed their completion deadline. 26 of 780 observed slots lacked an on-time completion. 0 of 780 scheduled slots lacked a recorder outcome.

| Metric (ms) | Samples | p50 | p95 | p99 | Maximum |
|---|---:|---:|---:|---:|---:|
| release_lateness | 762 | 0.5127 | 1.7022 | 2.3291 | 3.9440 |
| host_validated_rtt | 762 | 1.5695 | 2.8509 | 3.8095 | 4.3384 |
| host_cycle_from_release | 762 | 6.1046 | 8.9719 | 10.1816 | 12.2180 |
| host_physics | 762 | 3.2991 | 5.3619 | 5.8357 | 7.7768 |
| guest_service | 762 | 0.0655 | 0.2458 | 0.3570 | 0.4393 |
| inter_attempt_release | 759 | 10.0487 | 11.2900 | 19.7083 | 20.5692 |
| release_spacing_error | 759 | 0.1797 | 1.2783 | 1.8679 | 2.1792 |
| guest_decode | 762 | 0.0127 | 0.0242 | 0.0663 | 0.1524 |
| guest_register_guard | 762 | 0.0001 | 0.0002 | 0.0002 | 0.0004 |
| guest_policy | 762 | 0.0005 | 0.0010 | 0.0017 | 0.0109 |
| guest_proposal_guard | 762 | 0.0001 | 0.0001 | 0.0001 | 0.0074 |

## Loaded

645 attempted requests produced 2580 physics substeps. 645 requests have all four guest stage timings. 3 of 3 trials met load and affinity checks.

118 of 645 attempts missed their completion deadline. 253 of 780 observed slots lacked an on-time completion. 0 of 780 scheduled slots lacked a recorder outcome.

| Metric (ms) | Samples | p50 | p95 | p99 | Maximum |
|---|---:|---:|---:|---:|---:|
| release_lateness | 645 | 0.4564 | 1.8045 | 2.5425 | 3.7952 |
| host_validated_rtt | 645 | 2.2407 | 5.7606 | 6.6426 | 7.9872 |
| host_cycle_from_release | 645 | 6.8571 | 11.7326 | 14.9302 | 18.7977 |
| host_physics | 645 | 3.1461 | 7.1359 | 8.5740 | 10.9771 |
| guest_service | 645 | 0.1985 | 3.6549 | 4.4714 | 4.9327 |
| inter_attempt_release | 642 | 10.0791 | 20.2125 | 21.0860 | 21.9551 |
| release_spacing_error | 642 | 0.1751 | 1.3924 | 2.1045 | 2.5511 |
| guest_decode | 645 | 0.0128 | 0.0270 | 0.0407 | 0.0797 |
| guest_register_guard | 645 | 0.0001 | 0.0002 | 0.0005 | 0.0009 |
| guest_policy | 645 | 0.0006 | 0.0013 | 0.0023 | 0.0822 |
| guest_proposal_guard | 645 | 0.0001 | 0.0001 | 0.0002 | 0.0006 |

Quantiles use the nearest rank. Recorded maxima apply to these sessions on this virtual target. The per-trial JSON records, original guest stderr and compressed slot files retain missing values, STOP reasons and approval decisions.
