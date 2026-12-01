# Paced native controller results

Evidence collection **MEASURED**. All 10 ms scheduled deadlines met **FAIL**.

Each trial scheduled 260 releases. Guest and host times use independent clocks.

| Trial | Guest load | Sent | Approved | Late/failed attempts | Skipped | After STOP | Hard timeouts | First late / skipped / timeout slot | Load CPU |
|---:|---|---:|---:|---:|---:|---:|---:|---|---:|
| 1 | idle | 252 | 252 | 7 | 8 | 0 | 0 | 1 / 2 / — | 0.0% |
| 2 | loaded | 205 | 205 | 47 | 55 | 0 | 0 | 1 / 2 / — | 43.4% |
| 3 | loaded | 230 | 230 | 27 | 30 | 0 | 0 | 1 / 2 / — | 44.2% |
| 4 | idle | 247 | 247 | 9 | 13 | 0 | 0 | 1 / 2 / — | 0.0% |
| 5 | idle | 250 | 250 | 9 | 10 | 0 | 0 | 1 / 2 / — | 0.0% |
| 6 | loaded | 210 | 210 | 46 | 50 | 0 | 0 | 1 / 2 / — | 42.3% |

## Idle

749 attempted requests produced 2996 physics substeps. 749 requests have all four guest stage timings. 3 of 3 trials met load and affinity checks.

25 of 749 attempts missed their completion deadline. 56 of 780 observed slots lacked an on-time completion. 0 of 780 scheduled slots lacked a recorder outcome.

| Metric (ms) | Samples | p50 | p95 | p99 | Maximum |
|---|---:|---:|---:|---:|---:|
| release_lateness | 749 | 0.3549 | 0.6254 | 1.0235 | 6.6473 |
| host_validated_rtt | 749 | 4.4178 | 5.9265 | 7.7499 | 16.3087 |
| host_cycle_from_release | 749 | 7.1228 | 9.4616 | 11.6261 | 19.0753 |
| host_physics | 749 | 1.9321 | 2.8646 | 3.6067 | 3.8302 |
| guest_service | 749 | 0.3471 | 0.6469 | 0.7941 | 3.8974 |
| inter_attempt_release | 746 | 10.0275 | 10.8424 | 20.1315 | 20.5430 |
| release_spacing_error | 746 | 0.1423 | 0.4607 | 2.4305 | 6.5503 |
| guest_decode | 749 | 0.0300 | 0.0605 | 0.1484 | 0.2730 |
| guest_register_guard | 749 | 0.0002 | 0.0004 | 0.0005 | 0.2284 |
| guest_policy | 749 | 0.0016 | 0.0022 | 0.0041 | 0.1614 |
| guest_proposal_guard | 749 | 0.0002 | 0.0002 | 0.0003 | 0.1795 |

## Loaded

645 attempted requests produced 2580 physics substeps. 645 requests have all four guest stage timings. 3 of 3 trials met load and affinity checks.

120 of 645 attempts missed their completion deadline. 255 of 780 observed slots lacked an on-time completion. 0 of 780 scheduled slots lacked a recorder outcome.

| Metric (ms) | Samples | p50 | p95 | p99 | Maximum |
|---|---:|---:|---:|---:|---:|
| release_lateness | 645 | 0.3658 | 0.6100 | 0.8093 | 5.2692 |
| host_validated_rtt | 645 | 4.9155 | 8.4410 | 9.9902 | 13.1170 |
| host_cycle_from_release | 645 | 7.8778 | 11.6069 | 13.1702 | 17.8024 |
| host_physics | 645 | 2.0313 | 3.1300 | 4.0416 | 5.8691 |
| guest_service | 645 | 0.5998 | 3.8397 | 4.7470 | 5.4463 |
| inter_attempt_release | 642 | 10.0692 | 20.1158 | 20.3438 | 20.4621 |
| release_spacing_error | 642 | 0.1473 | 0.4385 | 1.8001 | 5.1681 |
| guest_decode | 645 | 0.0295 | 0.0739 | 0.2134 | 0.4433 |
| guest_register_guard | 645 | 0.0002 | 0.0004 | 0.0005 | 0.0008 |
| guest_policy | 645 | 0.0016 | 0.0021 | 0.0026 | 0.0397 |
| guest_proposal_guard | 645 | 0.0002 | 0.0003 | 0.0005 | 0.0369 |

Quantiles use the nearest rank. Recorded maxima apply to these sessions on this virtual target. The per-trial JSON records, original guest stderr and compressed slot files retain missing values, STOP reasons and approval decisions.
