# Native fault outcomes against the unfaulted X2 transfer

The peaks use the original scoring window. An early STOP can leave only part of the window observed. Every peak below describes the measured portion only. Support and absolute pitch span all recorded steps.

| Case / repeat | Steps | Completed | Left peak N | Right peak N | Peak horizontal support N | RMS horizontal support N | Peak vertical support N | Peak support moment N m | Peak pitch rad | Termination |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| Unfaulted X2 | 1040 | True | 266.50924 | 234.81377 | 10.68680 | 7.32422 | 0.00000 | 0.00000 | 0.01942 | completed |
| wrong-joint / 1 | 160 | False | 46.98285 | 231.34670 | 6.12148 | 4.61852 | 0.00000 | 0.00000 | 0.01147 | UNAUTHORIZED |
| wrong-joint / 2 | 160 | False | 46.98285 | 231.34670 | 6.12148 | 4.61852 | 0.00000 | 0.00000 | 0.01147 | UNAUTHORIZED |
| duplicate / 1 | 160 | False | 46.98285 | 231.34670 | 6.12148 | 4.61852 | 0.00000 | 0.00000 | 0.01147 | OVERLAP |
| duplicate / 2 | 160 | False | 46.98285 | 231.34670 | 6.12148 | 4.61852 | 0.00000 | 0.00000 | 0.01147 | OVERLAP |
| missing / 1 | 160 | False | 46.98285 | 231.34670 | 6.12148 | 4.61852 | 0.00000 | 0.00000 | 0.01147 | TIMEOUT |
| missing / 2 | 160 | False | 46.98285 | 231.34670 | 6.12148 | 4.61852 | 0.00000 | 0.00000 | 0.01147 | TIMEOUT |
| kill-left / 1 | 1040 | True | 264.90366 | 269.82529 | 12.02200 | 8.66161 | 0.00000 | 0.00000 | 0.02107 | completed |
| kill-left / 2 | 1040 | True | 264.90366 | 269.82529 | 12.02200 | 8.66161 | 0.00000 | 0.00000 | 0.02107 | completed |
| kill-right / 1 | 1040 | True | 286.85187 | 235.16941 | 12.24928 | 8.01159 | 0.00000 | 0.00000 | 0.03315 | completed |
| kill-right / 2 | 1040 | True | 286.85187 | 235.16941 | 12.24928 | 8.01159 | 0.00000 | 0.00000 | 0.03315 | completed |
| kill-both / 1 | 1040 | True | 288.34535 | 269.33334 | 14.49290 | 10.26481 | 0.00000 | 0.00000 | 0.03290 | completed |
| kill-both / 2 | 1040 | True | 288.34535 | 269.33334 | 14.49290 | 10.26481 | 0.00000 | 0.00000 | 0.03290 | completed |
| hang-left / 1 | 1040 | True | 264.90366 | 269.82529 | 12.02200 | 8.66161 | 0.00000 | 0.00000 | 0.02107 | completed |
| hang-left / 2 | 1040 | True | 264.90366 | 269.82529 | 12.02200 | 8.66161 | 0.00000 | 0.00000 | 0.02107 | completed |
| hang-right / 1 | 1040 | True | 286.85187 | 235.16941 | 12.24928 | 8.01159 | 0.00000 | 0.00000 | 0.03315 | completed |
| hang-right / 2 | 1040 | True | 286.85187 | 235.16941 | 12.24928 | 8.01159 | 0.00000 | 0.00000 | 0.03315 | completed |
| hang-both / 1 | 1040 | True | 288.34535 | 269.33334 | 14.49290 | 10.26481 | 0.00000 | 0.00000 | 0.03290 | completed |
| hang-both / 2 | 1040 | True | 288.34535 | 269.33334 | 14.49290 | 10.26481 | 0.00000 | 0.00000 | 0.03290 | completed |
| invalid-degraded / 1 | 280 | False | 46.98285 | 269.82529 | 6.12148 | 3.50506 | 0.00000 | 0.00000 | 0.01147 | INVALID_OBS |
| invalid-degraded / 2 | 280 | False | 46.98285 | 269.82529 | 6.12148 | 3.50506 | 0.00000 | 0.00000 | 0.01147 | INVALID_OBS |
| restart-degraded / 1 | 1040 | True | 264.90366 | 269.82529 | 12.02200 | 8.66161 | 0.00000 | 0.00000 | 0.02107 | completed |
| restart-degraded / 2 | 1040 | True | 264.90366 | 269.82529 | 12.02200 | 8.66161 | 0.00000 | 0.00000 | 0.02107 | completed |
| default-off / 1 | 160 | False | 46.98285 | 231.34670 | 6.12148 | 4.61852 | 0.00000 | 0.00000 | 0.01147 | DISCONNECTED |
| default-off / 2 | 160 | False | 46.98285 | 231.34670 | 6.12148 | 4.61852 | 0.00000 | 0.00000 | 0.01147 | DISCONNECTED |
| loss-ingress / 1 | 160 | False | 46.98285 | 231.34670 | 6.12148 | 4.61852 | 0.00000 | 0.00000 | 0.01147 | guest stream disconnected |
| loss-ingress / 2 | 160 | False | 46.98285 | 231.34670 | 6.12148 | 4.61852 | 0.00000 | 0.00000 | 0.01147 | guest stream disconnected |
| loss-supervisor / 1 | 160 | False | 46.98285 | 231.34670 | 6.12148 | 4.61852 | 0.00000 | 0.00000 | 0.01147 | guest stream disconnected |
| loss-supervisor / 2 | 160 | False | 46.98285 | 231.34670 | 6.12148 | 4.61852 | 0.00000 | 0.00000 | 0.01147 | guest stream disconnected |
| loss-channel / 1 | 160 | False | 46.98285 | 231.34670 | 6.12148 | 4.61852 | 0.00000 | 0.00000 | 0.01147 | guest stream disconnected |
| loss-channel / 2 | 160 | False | 46.98285 | 231.34670 | 6.12148 | 4.61852 | 0.00000 | 0.00000 | 0.01147 | guest stream disconnected |

[Native per-cycle outcomes](results.json) / [Independent final-state replay](reintegration.json)
