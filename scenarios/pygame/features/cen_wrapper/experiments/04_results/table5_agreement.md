## Table 5: Agreement with several proxy rounds per tick.

Setting of Table 1 (R_L = R_f = 500); means over 50 seeds per algorithm. Broadcasts are the ticks until the final allocation, and leader ms/tick is the leader's allocation time per tick until then. Time to agreement assumes a 100 ms tick, extended when computation takes longer.

| Algorithm | Measure | 1 | 5 | 10 | 15 | Relay |
|---|---|---|---|---|---|---|
| Hungarian | Broadcasts | 4.6 | 4.6 | 4.6 | 4.6 | 4.2 |
|  | Leader ms/tick | 0.4 | 1.9 | 3.8 | 5.8 | -- |
|  | Time (s) | 0.46 | 0.46 | 0.46 | 0.46 | 0.42 |
| CBBA | Broadcasts | 64.0 | 28.4 | 19.8 | 16.7 | 87.9 |
|  | Leader ms/tick | 9.3 | 46.2 | 94.3 | 146.1 | -- |
|  | Time (s) | 6.40 | 2.84 | 2.14 | 2.49 | 8.79 |
| GRAPE | Broadcasts | 66.8 | 25.8 | 19.4 | 14.8 | 63.1 |
|  | Leader ms/tick | 0.2 | 1.0 | 2.0 | 2.9 | -- |
|  | Time (s) | 6.68 | 2.58 | 1.94 | 1.48 | 6.31 |

## Supporting numbers

Per design: converged runs; broadcasts, mean [95% t-interval]; leader and critical (max of leader and slowest follower) allocation time per tick over ticks 1..t_f, mean / p95 / max in ms; T(P) in seconds for other tick lengths P; total allocation time to t_f (leader + all followers), ms; final allocation compared with K=1 (same allocation, team utility / K=1), mean final conflicts and unclaimed tasks.

### Hungarian

| Design | converged | broadcasts | leader ms/tick mean/p95/max | critical ms/tick mean/p95/max | T(0 ms) s | T(10 ms) s | T(50 ms) s | T(100 ms) s | T(200 ms) s | T(500 ms) s | T(1000 ms) s | total ms | same alloc. as K=1 | utility / K=1 | conflicts | unclaimed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| proxy K=1 | 50/50 | 4.6 [4.3, 4.9] | 0.4 / 0.7 / 0.8 | 0.4 / 0.7 / 0.8 | 0.00 | 0.05 | 0.23 | 0.46 | 0.92 | 2.30 | 4.60 | 3 | 50/50 | 1.000 | 0.00 | 0.00 |
| proxy K=5 | 50/50 | 4.6 [4.3, 4.9] | 1.9 / 3.2 / 4.0 | 1.9 / 3.2 / 4.0 | 0.01 | 0.05 | 0.23 | 0.46 | 0.92 | 2.30 | 4.60 | 10 | 50/50 | 1.000 | 0.00 | 0.00 |
| proxy K=10 | 50/50 | 4.6 [4.3, 4.9] | 3.8 / 6.4 / 7.6 | 3.8 / 6.4 / 7.6 | 0.02 | 0.05 | 0.23 | 0.46 | 0.92 | 2.30 | 4.60 | 19 | 50/50 | 1.000 | 0.00 | 0.00 |
| proxy K=15 | 50/50 | 4.6 [4.3, 4.9] | 5.8 / 9.3 / 12.1 | 5.8 / 9.3 / 12.1 | 0.03 | 0.05 | 0.23 | 0.46 | 0.92 | 2.30 | 4.60 | 28 | 50/50 | 1.000 | 0.00 | 0.00 |
| relay | 50/50 | 4.2 [4.0, 4.5] | 0 | 0.1 / 0.1 / 0.2 | 0.00 | 0.04 | 0.21 | 0.42 | 0.85 | 2.12 | 4.24 | 2 | 50/50 | 1.000 | 0.00 | 0.00 |

Time to agreement (100 ms tick) / Relay: proxy K=1: 1.08, proxy K=5: 1.08, proxy K=10: 1.08, proxy K=15: 1.08

### CBBA

| Design | converged | broadcasts | leader ms/tick mean/p95/max | critical ms/tick mean/p95/max | T(0 ms) s | T(10 ms) s | T(50 ms) s | T(100 ms) s | T(200 ms) s | T(500 ms) s | T(1000 ms) s | total ms | same alloc. as K=1 | utility / K=1 | conflicts | unclaimed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| proxy K=1 | 50/50 | 64.0 [50.6, 77.3] | 9.3 / 13.9 / 24.1 | 9.3 / 13.9 / 24.1 | 0.60 | 0.69 | 3.20 | 6.40 | 12.79 | 31.98 | 63.96 | 1148 | 50/50 | 1.000 | 0.00 | 0.00 |
| proxy K=5 | 50/50 | 28.4 [22.8, 34.0] | 46.2 / 68.4 / 85.8 | 46.2 / 68.4 / 85.8 | 1.31 | 1.31 | 1.52 | 2.84 | 5.68 | 14.20 | 28.40 | 1558 | 50/50 | 1.000 | 0.00 | 0.00 |
| proxy K=10 | 50/50 | 19.8 [16.4, 23.2] | 94.3 / 139.2 / 176.3 | 94.3 / 139.2 / 176.3 | 1.86 | 1.86 | 1.88 | 2.14 | 3.96 | 9.89 | 19.78 | 2035 | 50/50 | 1.000 | 0.00 | 0.00 |
| proxy K=15 | 50/50 | 16.7 [14.2, 19.1] | 146.1 / 219.1 / 301.1 | 146.1 / 219.1 / 301.1 | 2.43 | 2.43 | 2.43 | 2.49 | 3.38 | 8.33 | 16.66 | 2576 | 50/50 | 1.000 | 0.00 | 0.00 |
| relay | 50/50 | 87.9 [74.8, 101.0] | 0 | 1.4 / 1.8 / 3.4 | 0.12 | 0.88 | 4.39 | 8.79 | 17.58 | 43.95 | 87.90 | 1518 | 50/50 | 1.000 | 0.00 | 0.00 |

Time to agreement (100 ms tick) / Relay: proxy K=1: 0.73, proxy K=5: 0.32, proxy K=10: 0.24, proxy K=15: 0.28

### GRAPE

| Design | converged | broadcasts | leader ms/tick mean/p95/max | critical ms/tick mean/p95/max | T(0 ms) s | T(10 ms) s | T(50 ms) s | T(100 ms) s | T(200 ms) s | T(500 ms) s | T(1000 ms) s | total ms | same alloc. as K=1 | utility / K=1 | conflicts | unclaimed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| proxy K=1 | 50/50 | 66.8 [64.5, 69.1] | 0.2 / 0.3 / 0.8 | 0.3 / 0.3 / 39.8 | 0.02 | 0.67 | 3.34 | 6.68 | 13.36 | 33.40 | 66.80 | 34 | 50/50 | 1.000 | 9.98 | 0.00 |
| proxy K=5 | 50/50 | 25.8 [23.9, 27.6] | 1.0 / 1.4 / 2.7 | 1.0 / 1.4 / 2.7 | 0.03 | 0.26 | 1.29 | 2.58 | 5.16 | 12.89 | 25.78 | 32 | 0/50 | 0.993 | 10.00 | 0.00 |
| proxy K=10 | 50/50 | 19.4 [18.1, 20.7] | 2.0 / 2.7 / 4.0 | 2.0 / 2.7 / 4.0 | 0.04 | 0.19 | 0.97 | 1.94 | 3.88 | 9.70 | 19.40 | 43 | 0/50 | 0.978 | 10.00 | 0.00 |
| proxy K=15 | 50/50 | 14.8 [13.2, 16.4] | 2.9 / 3.9 / 6.5 | 2.9 / 3.9 / 6.5 | 0.04 | 0.15 | 0.74 | 1.48 | 2.96 | 7.41 | 14.82 | 46 | 0/50 | 0.950 | 10.00 | 0.00 |
| relay | 50/50 | 63.1 [61.0, 65.2] | 0 | 0.0 / 0.1 / 0.4 | 0.00 | 0.63 | 3.15 | 6.31 | 12.62 | 31.55 | 63.10 | 30 | 1/50 | 1.009 | 9.98 | 0.00 |

Time to agreement (100 ms tick) / Relay: proxy K=1: 1.06, proxy K=5: 0.41, proxy K=10: 0.31, proxy K=15: 0.23

