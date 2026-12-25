## Section 5.4: the leader's load with larger teams (R_f = 150, R_L = 500, 20 seeds)

Processing per tick in ms (mean over seeds). Proxy leader per proxy = the Proxy leader's processing per tick / mean in-range followers. In-range follower Proxy / Relay and team Proxy / Relay are ratios of the means; team with a paired bootstrap 95% interval.

| Algorithm | followers | tasks | in-range followers (Proxy) | Proxy leader ms/tick | Proxy leader ms per proxy | Relay in-range follower ms/tick | Proxy in-range follower ms/tick | in-range follower Proxy / Relay | team ms/tick Proxy / Relay |
|---|---|---|---|---|---|---|---|---|---|
| Hungarian | 15 | 15 | 9.4 | 0.54 | 0.057 | 0.077 | 0.029 | 37% | 1.06 [1.04, 1.08] |
| Hungarian | 30 | 30 | 16.9 | 2.36 | 0.138 | 0.158 | 0.036 | 23% | 1.07 [1.05, 1.09] |
| Hungarian | 60 | 60 | 33.8 | 16.67 | 0.491 | 0.484 | 0.057 | 12% | 1.09 [1.06, 1.13] |
| CBBA | 15 | 60 | 10.4 | 5.95 | 0.571 | 0.623 | 0.039 | 6% | 0.98 [0.96, 0.99] |
| CBBA | 30 | 120 | 19.6 | 24.06 | 1.224 | 1.293 | 0.050 | 4% | 0.98 [0.97, 0.99] |
| CBBA | 60 | 240 | 36.6 | 93.10 | 2.537 | 2.563 | 0.054 | 2% | 1.00 [0.98, 1.03] |
| GRAPE | 40 | 10 | 23.5 | 0.31 | 0.013 | 0.042 | 0.030 | 72% | 1.02 [0.99, 1.04] |
| GRAPE | 80 | 20 | 44.9 | 0.97 | 0.022 | 0.064 | 0.040 | 62% | 0.95 [0.94, 0.97] |
| GRAPE | 160 | 40 | 85.1 | 3.65 | 0.043 | 0.104 | 0.056 | 54% | 0.93 [0.92, 0.95] |

In-range follower Proxy / Relay: 2-72%. Team Proxy / Relay: 0.93-1.09.

## Supporting numbers

Per design: completed missions; Leader ms/tick (whole BT tick) and leader alloc ms/tick (AssignTask only); out-of-range follower ms/tick; team ms/tick; team alloc ms/tick; kB broadcast per tick (compact JSON, _measure_hooks.encoded_size); travel and completion time, Proxy / Relay ratio of the means.

| Algorithm | followers | tasks | Design | completed | leader ms/tick | leader alloc ms/tick | out-of-range follower ms/tick | team ms/tick | team alloc ms/tick | kB/tick | travel P/R | time P/R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Hungarian | 15 | 15 | Proxy | 20/20 | 0.54 | 0.45 | 0.042 | 1.04 | 0.54 | 14.6 | 1.000 | 1.000 |
| Hungarian | 15 | 15 | Relay | 20/20 | 0.03 | 0.00 | 0.039 | 0.98 | 0.54 | 18.4 |  |  |
| Hungarian | 30 | 30 | Proxy | 20/20 | 2.36 | 2.16 | 0.073 | 3.93 | 2.69 | 54.0 | 0.992 | 1.004 |
| Hungarian | 30 | 30 | Relay | 20/20 | 0.06 | 0.00 | 0.070 | 3.67 | 2.53 | 66.4 |  |  |
| Hungarian | 60 | 60 | Proxy | 20/20 | 16.67 | 16.04 | 0.192 | 23.64 | 19.83 | 242.5 | 0.998 | 0.767 |
| Hungarian | 60 | 60 | Relay | 19/20 | 0.32 | 0.00 | 0.190 | 21.76 | 18.13 | 284.1 |  |  |
| CBBA | 15 | 60 | Proxy | 20/20 | 5.95 | 5.82 | 0.305 | 7.74 | 7.02 | 19.9 | 1.003 | 0.990 |
| CBBA | 15 | 60 | Relay | 20/20 | 0.04 | 0.00 | 0.300 | 7.94 | 7.27 | 27.6 |  |  |
| CBBA | 30 | 120 | Proxy | 20/20 | 24.06 | 23.76 | 0.809 | 33.55 | 31.76 | 77.6 | 0.999 | 0.991 |
| CBBA | 30 | 120 | Relay | 20/20 | 0.09 | 0.00 | 0.829 | 34.28 | 32.51 | 104.4 |  |  |
| CBBA | 60 | 240 | Proxy | 20/20 | 93.10 | 92.52 | 1.391 | 127.67 | 123.92 | 360.3 | 1.005 | 0.959 |
| CBBA | 60 | 240 | Relay | 20/20 | 0.15 | 0.00 | 1.403 | 127.20 | 123.33 | 448.2 |  |  |
| GRAPE | 40 | 10 | Proxy | 20/20 | 0.31 | 0.17 | 0.035 | 1.60 | 0.32 | 15.2 | 0.980 | 0.977 |
| GRAPE | 40 | 10 | Relay | 20/20 | 0.04 | 0.00 | 0.033 | 1.57 | 0.38 | 15.7 |  |  |
| GRAPE | 80 | 20 | Proxy | 20/20 | 0.97 | 0.62 | 0.051 | 4.56 | 1.17 | 52.1 | 0.947 | 0.938 |
| GRAPE | 80 | 20 | Relay | 20/20 | 0.12 | 0.00 | 0.050 | 4.79 | 1.36 | 54.6 |  |  |
| GRAPE | 160 | 40 | Proxy | 20/20 | 3.65 | 2.52 | 0.079 | 14.40 | 4.86 | 223.1 | 1.379 | 1.181 |
| GRAPE | 160 | 40 | Relay | 20/20 | 0.46 | 0.00 | 0.079 | 15.43 | 5.53 | 226.6 |  |  |
