# Experiments for "Hybrid Centralised–Decentralised MRTA under Limited Leader Communication Range"

This folder holds the scripts behind the simulation results of the paper (AAMAS 2027, Section 5: Tables 1–5, Figure 3
and the results quoted in the text of Section 5.4). The ROS 2 / Webots validation of Section 6 (Table 6, Figure 4) is
not in this folder. The numbered folders are used in order: run the experiments (01), which write their data (02);
analyse the data (03), which writes the results (04).

```
experiments/
  01_scripts/    experiment runners (each run is one headless simulation; results are appended to a CSV in 02_data/)
  02_data/       result CSVs, one per runner (not part of the repository, see "Data" below)
  03_analysis/   scripts that turn the CSVs into the paper's tables and figure
  04_results/    the analysis output, one Markdown file per analysis script
  04_results/rerun_261011/   the analysis of a full rerun of the Section 5.2–5.3 runners with this code on 2026-10-11
```

## Overview

| Paper | Runner (`01_scripts/`) | Data (`02_data/`) | Analysis (`03_analysis/`) → result (`04_results/`) |
|---|---|---|---|
| §5.2, first paragraph: full-coverage equivalence (150 static instances) | `run_sec52_full_coverage.py` | `sec52_full_coverage.csv` | `sec52_full_coverage.py` → `.md` |
| §5.2, Table 1: static boundary conflicts under mechanism ablation | `run_table1_static_conflicts.py` | `table1_seeds.json`, `table1_proxy_ablation.csv`, `table1_relay_deconly.csv`, `table1_solver.csv`, `table1_solver_slots.csv` | `table1_static_conflicts.py` → `.md` |
| §5.2, Table 2: boundary chattering under mechanism ablation | `run_table2_chattering.py` | `table2_chattering.csv` | `table2_chattering.py` → `.md` |
| §5.3, Figure 3: Leader-as-proxy vs Dec-only | `run_fig3_proxy_vs_deconly.py` | `fig3_proxy_vs_deconly.csv` | `fig3_proxy_vs_deconly.py` → `.md` |
| §5.3, Tables 3 and 4: vs Solver and Relay; communication | `run_table3_table4_dynamic.py` (+ Figure 3's runs) | `table3_table4_dynamic.csv`, `fig3_proxy_vs_deconly.csv` | `table3_table4_dynamic.py` → `.md` |
| §5.4, Table 5: agreement with several proxy rounds per tick | `run_table5_agreement.py` | `table5_agreement.csv`, `table1_seeds.json` | `table5_agreement.py` → `.md` |
| §5.4, second paragraph: the leader's load with larger teams | `run_sec54_scaling.py` | `sec54_scaling.csv` | `sec54_scaling.py` → `.md` |
| §5.4, last paragraph: robustness under impaired links | `run_sec54_robustness.py` | `sec54_robustness.csv` | `sec54_robustness.py` → `.md` |

Shared code:
- `01_scripts/common.py`: config files, designs and their behaviour trees, teams, metrics.
- `_campaign.py`: parallel, resumable campaign driver.
- `_run_single.py`: one dynamic run, with optional link impairments.
- `_run_static.py`: one static run.
- `_measure_hooks.py`, `_run_measured.py`, `_campaign_measured.py`: run the unchanged runners with added measurements (execution time, message size, several proxy rounds per tick) for Table 5 and the team-size test.
- `03_analysis/_report.py`: data folder, writing the output to `04_results/`.
- `03_analysis/_load.py`: long-format CSV to one row per run; confidence intervals.

## Requirements and how to run

- Python with `pygame`, `numpy`, `scipy` and `pandas`.
  - Sections 5.2–5.3 were run with Python 3.10 on Linux, except the Leader-as-proxy step of Table 1.
  - That step, Table 5 and Section 5.4 were run with Python 3.13 on Windows (numpy 2.3, pandas 3.0, pygame 2.6, scipy 1.17).
  - The measured campaigns record the versions they ran with in `02_data/<csv name>.provenance.jsonl`.
- **Runners** must be started from the root of the `autonomy_bt` repository, because they import the simulator (`core/`, `platforms/pygame/`) and the shared plugins (`plugins/`) relative to that folder. In the commands below, `S=scenarios/pygame/features/cen_wrapper/experiments/01_scripts`.
- Runners are **resumable**: a run whose key (seed, algorithm, design, radii, ...) is already in its CSV in `02_data/` is skipped. To regenerate a CSV, move the file away first.
- The numeric argument of a runner is the number of parallel workers (default 14; Table 1: 8; Table 5: 10; team size: 12). Runners that measure execution time (Table 5, team size) should use fewer workers than cores, with nothing else heavy on the computer.
- **Analysis** scripts read `02_data/` and can be run from anywhere, e.g. `python 03_analysis/table1_static_conflicts.py`.
  - Each prints its result and writes the same text to `04_results/<script name>.md`: first the paper's table or figure with the paper's rows, columns and values, then "Supporting numbers" (counts, confidence intervals and other numbers quoted in the text).
  - The environment variables `DATA_DIR` and `RESULTS_DIR` change the two folders.
  - On Windows, set `PYTHONIOENCODING=utf-8`, as the output contains non-ASCII characters.

## Data

The CSVs are not part of the repository (`02_data/` is ignored by git); they are kept by the authors. Every file in
`04_results/` was generated from these data with the analysis scripts of this folder.

## Reproducibility

- **Hungarian and GRAPE** are deterministic. A rerun reproduces every metric exactly (checked on the full Section 5.2–5.3 campaigns and on samples of the Section 5.4 runs), except two things that depend on the computer and the clock:
  - execution times (`*_ms*`, `wall_clock_seconds`);
  - message sizes in bytes, which vary by a few bytes because messages carry wall-clock time stamps.
- **CBBA** varies slightly from run to run: its consensus time stamps use `int(time.time())` (`plugins/mrta/cbba/cbba.py`). Reruns stay within the run-to-run band of the paper's data, and every conclusion holds.
- **Table 1:** earlier, the Leader-as-proxy step of `run_table1_static_conflicts.py` ended by the simulator's wall-clock rule (allocation unchanged for 1 s of real time). It now uses the 300-tick rule stated in the paper, like the other steps. Table 1 is identical under both rules.

## Common setting (paper §5.1)

- Arena 1400 × 1000, leader fixed at (700, 500), robot speed 0.5 per tick, reward λ^(d/v) / |C|^α with λ = 0.999.
- Teams in every experiment except the team-size test (`DENSE_TEAM`, `DENSE_TASK_REGION`, `team_of()` in `common.py`):
  - CBBA: 15 followers / 60 tasks, bundle 4, full bundle reset, tasks in [40, 1300] × [40, 700];
  - Hungarian: 15 / 15;
  - GRAPE: 40 / 10.
- Seeds:
  - Dynamic experiments and the full-coverage test use seeds 1–50.
  - Table 1 uses the 50 seeds in `02_data/table1_seeds.json`. With 15 followers at R_f = R_L = 500, these are the first 45 seeds whose follower graph is connected without the leader, then the first 5 whose team graph is connected only through the leader.
- Static runs end when the allocation has not changed for 300 ticks (cap 6000). Dynamic runs end when all tasks are complete or at the tick limit (CBBA 12,000, GRAPE 4,000, Hungarian 8,000).
- Design labels in the CSVs (`system` column) and the behaviour trees they use (XML files in `cen_wrapper/`):

| Paper | CSV label | Leader BT | Follower BT |
|---|---|---|---|
| Leader-as-proxy (Full: both chattering slots) | `hybrid_rules` | `bt_leader_proxy.xml` | `bt_follower_proxy.xml` |
| Leader-as-relay | `relay_hold` | `bt_leader_relay.xml` | `bt_follower_relay.xml` |
| Leader-as-solver | `solver_commit` | `bt_leader_solver.xml` | `bt_follower_solver.xml` (GRAPE: `bt_follower_solver_grape.xml`) |
| Dec-only | `hybrid_rules` with `leader_radius` 0 | as Leader-as-proxy | as Leader-as-proxy |

These are the final trees, at the top level of `cen_wrapper/`.
- **Table 2 variants** (`hybrid`, `hybrid_iso`, `hybrid_adopt`, `relay`, `solver`, `solver_nograce`, `solver_noreset`, `solver_nocommit`) use the trees in `cen_wrapper/bt_ablation/`. Each is named after the component it removes (e.g. `bt_follower_proxy_no_adopt.xml`; `_no_rules` = every rule removed).
- **Static runs** (Section 5.2, Table 1, Table 5) use `cen_wrapper/bt_static/`, where robots halt once assigned.
- All trees are listed in `DYNAMIC_SYSTEMS`, `STATIC_SYSTEMS` and `ABLATION_LEADER_BT` of `common.py` and in the runners.
- The BT nodes (CentralisationWrapper, EmitProxyMessage, AdoptProxyState, KeepPlanWhenIsolated, ResetProtocolState, ...) are in `plugins/cen_wrapper/bt_nodes.py`.

## Section 5.2 — Design validation

### Full-coverage equivalence (first paragraph of §5.2)

Static, every communication radius 2000 (every robot reaches every other one), seeds 1–50, three algorithms: 150
instances. Each instance is run three times, and the final allocation of Leader-as-proxy is compared with the other two:

| CSV `mode` | Design | Trees | Radii |
|---|---|---|---|
| `wrapper` | Leader-as-proxy | `bt_static/bt_leader_proxy.xml`, `bt_static/bt_follower_proxy.xml` | R_L = R_f = 2000 |
| `dec` | fully connected decentralised execution (no leader) | `bt_static/bt_follower_dec.xml` | R_f = 2000 |
| `baseline` | Leader-as-solver (SGA / Hungarian / centralised GRAPE) | `bt_static/bt_leader_solver.xml`, `bt_static/bt_follower_solver.xml` (GRAPE: `bt_static/bt_follower_dec.xml`) | R_L = R_f = 2000 |

```
python $S/run_sec52_full_coverage.py 14        # -> 02_data/sec52_full_coverage.csv (450 runs, about 7 min)
```

`04_results/sec52_full_coverage.md`: per algorithm, the instances where Proxy equals Dec-only and where Proxy equals
the solver (paper: 50 / 50 each); supporting: converged runs and the mean tick of the last allocation change.

### Table 1 — static boundary conflicts

Static, R_L = R_f = 500, CBBA and Hungarian, the 50 seeds of `table1_seeds.json`.

```
python $S/run_table1_static_conflicts.py proxy         # Leader-as-proxy: None / Inbound / Outbound / Both -> table1_proxy_ablation.csv
python $S/run_table1_static_conflicts.py relay_dec     # Leader-as-relay and Dec-only                     -> table1_relay_deconly.csv
python $S/run_table1_static_conflicts.py solver        # Leader-as-solver, Both                            -> table1_solver.csv
python $S/run_table1_static_conflicts.py solver_slots  # Leader-as-solver: None / Inbound / Outbound       -> table1_solver_slots.csv
```

`04_results/table1_static_conflicts.md`: Table 1 (mean final conflicts per group, seeds with a conflict in
parentheses); supporting: total conflicts per group and the Leader-as-solver conflict types.

### Table 2 — boundary chattering

Dynamic, R_f = 150, R_L = 500, seeds 1–50, eleven design/slot combinations × three algorithms.

```
python $S/run_table2_chattering.py 14          # -> 02_data/table2_chattering.csv
```

`04_results/table2_chattering.md` contains:
- Table 2: runs with at least one chattering episode, with the crossings inside those episodes in parentheses, and the completed missions quoted in its note.
- Supporting numbers: all eleven configurations, and the completion time and travel of the ablated configurations.

A chattering episode is at least four range crossings by one follower with consecutive gaps below ten ticks
(`_run_single.py`).

## Section 5.3 — Dynamic comparison

### Figure 3 — Leader-as-proxy vs Dec-only

Dynamic, R_f ∈ {150, 500}, R_L ∈ {0, 150, 325, 500, 750} (R_L = 0 is Dec-only), seeds 1–50.

```
python $S/run_fig3_proxy_vs_deconly.py 14      # -> 02_data/fig3_proxy_vs_deconly.csv
```

`04_results/fig3_proxy_vs_deconly.md` contains:
- the plotted values of panels (a) travel (all seeds) and (b) completion time (seeds completed by both), as the mean per-seed ratio Proxy / Dec-only with its 95% error bar;
- supporting numbers: the confidence intervals, numbers of seed pairs, completed missions and chattering.

### Tables 3 and 4 — vs Leader-as-solver and Leader-as-relay; communication

Dynamic, R_f ∈ {150, 325, 500}, R_L ∈ {150, 325, 500, 750}, seeds 1–50. Leader-as-proxy at R_f 150 and 500 comes from
Figure 3's runs; this runner adds Proxy at R_f 325 and all Relay and Solver runs.

```
python $S/run_fig3_proxy_vs_deconly.py 14      # if not done yet
python $S/run_table3_table4_dynamic.py 14      # -> 02_data/table3_table4_dynamic.csv
```

`04_results/table3_table4_dynamic.md` contains:
- Table 3: mean per-seed ratios of travel (all seeds) and completion time (seeds completed by both).
- Table 4: ratio of mean fields broadcast per tick, followers + leader.
- Supporting numbers:
  - Table 4 with paired bootstrap 95% intervals, which give its grey values;
  - the ±5% equivalence test of Proxy and Relay quoted in Table 3's note (33/36 cells for travel, 34/36 for completion time), and the fewest seeds completed by both designs in a cell;
  - completed runs, the differences with 95% confidence intervals (Table 3's grey values), Proxy / Dec-only, chattering and team utility.

## Section 5.4 — Properties of Leader-as-proxy

### Table 5 — agreement with several proxy rounds per tick

The static setting of Table 1 (R_L = R_f = 500; CBBA and Hungarian on the 50 seeds of `table1_seeds.json`, GRAPE on
seeds 1–50) with 1, 5, 10 and 15 protocol rounds among the proxies per leader tick, and Leader-as-relay.
- The leader still broadcasts once per tick.
- The runs record, per tick until the final allocation, the leader's allocation time and the slowest follower's (`_measure_hooks.py`, `tick_log`).

```
python $S/run_table5_agreement.py 10           # -> 02_data/table5_agreement.csv (750 runs, about 15 min with 10 workers)
```

`04_results/table5_agreement.md`: Table 5 (broadcasts until the final allocation, the leader's allocation time per
tick, time to agreement with a 100 ms tick extended when computation takes longer). Supporting numbers:
- converged runs and intervals;
- the critical path (slowest robot) per tick;
- time to agreement for other tick lengths;
- the final allocation compared with one round (same allocation, team utility, conflicts);
- time to agreement relative to Relay.

The times are execution times on the experiment computer. They compare designs; they do not predict robot hardware.

### The leader's load with larger teams (second paragraph of §5.4)

Dynamic, R_f = 150, R_L = 500, the same arena, seeds 1–20, Leader-as-proxy and Leader-as-relay, with the team doubled
and quadrupled:
- Hungarian: 15 / 30 / 60 followers with as many tasks;
- CBBA: 15 / 30 / 60 followers with 60 / 120 / 240 tasks;
- GRAPE: 40 / 80 / 160 followers with 10 / 20 / 40 tasks.

```
python $S/run_sec54_scaling.py 12              # -> 02_data/sec54_scaling.csv (360 runs)
```

`04_results/sec54_scaling.md` contains:
- the Proxy leader's processing per tick and per proxy, against a Relay in-range follower's processing per tick;
- an in-range follower's processing per tick, Proxy / Relay (2–72% in the paper);
- the team's total processing per tick, Proxy / Relay with paired bootstrap 95% intervals (within 10% in the paper);
- supporting numbers: completed missions, allocation-only times, message sizes, travel and completion time.

### Robustness under impaired links (last paragraph of §5.4)

Dynamic, Leader-as-proxy with both slots, R_f = 150, R_L = 500, seeds 1–50, three algorithms, ten conditions
(`_run_single.py` options `delay_max`, `loss_p`, `burst`):
- no impairment;
- random delay of up to 3, 5 or 10 ticks per link and tick, with the order kept on each link;
- independent loss of 10, 20 or 30% on every link;
- Gilbert–Elliott bursty loss of 10, 20 or 30% on average, with a mean outage of 10 ticks.

```
python $S/run_sec54_robustness.py 14           # -> 02_data/sec54_robustness.csv (1,500 runs)
```

`04_results/sec54_robustness.md`: per algorithm and condition, completed missions, travel, completion time, duplicate
fraction and runs with chattering, and travel and completion time relative to no impairment (mean per-seed ratio with a
paired 95% interval).

## 04_results/rerun_261011/

The analysis of a full rerun of the Section 5.2–5.3 runners with this code on 2026-10-11 (Linux). Hungarian and GRAPE
results are identical to those in `04_results/`; CBBA results differ within its run-to-run band.
