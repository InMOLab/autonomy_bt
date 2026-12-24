"""Table 5: agreement with several proxy rounds per tick (paper Section 5.4).

The static setting of Table 1 (R_f = R_L = 500, CBBA / Hungarian on the 50 seeds of table1_seeds.json, GRAPE on seeds
1-50; a run ends when the allocation has not changed for 300 ticks, cap 6000), with the measurements of
_measure_hooks.py: `cost`, `payload` and `tick_log` (per tick up to the final allocation: the leader's allocation time
over all proxy rounds of the tick, the largest and the summed follower allocation time, and the proxy rounds run).
Designs (`design` column):
    proxy K=1 / 5 / 10 / 15   exactly K protocol rounds among the proxies per leader tick (K=1 = Leader-as-proxy as
                              in the rest of the paper); the leader still broadcasts once per tick
    relay                     Leader-as-relay
Timing: the allocation times are the runs' own execution times, so use fewer workers than cores (default 10) and
nothing else heavy on the machine.

Run from autonomy_bt/ (resumable):
  python scenarios/pygame/features/cen_wrapper/experiments/01_scripts/run_table5_agreement.py [workers]
Output: 02_data/table5_agreement.csv
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _campaign_measured as M  # noqa: E402
import common as C  # noqa: E402
import run_table1_static_conflicts as table1  # noqa: E402

KEYS = ['setting', 'seed', 'algo', 'design', 'leader_radius', 'follower_radius']
ROUNDS = {'proxy K=1': 1, 'proxy K=5': 5, 'proxy K=10': 10, 'proxy K=15': 15}
MEASURE = {'cost': 1, 'payload': 1, 'termination': 'ticks', 'tick_log': 1}
RADIUS = 500


def designs(algo):
    wrapper = C.yaml_path('static', C.WRAPPER[algo])
    out = {name: {'yaml': wrapper, **C.STATIC_SYSTEMS['hybrid'], 'leader_radius': RADIUS, 'wrapper_rounds': k}
           for name, k in ROUNDS.items()}
    out['relay'] = {'yaml': wrapper, **C.STATIC_SYSTEMS['relay'], 'leader_radius': RADIUS}
    return out


def runs(measure=MEASURE):
    out = []
    for algo in C.ALGOS:
        seeds = range(1, 51) if algo == 'grape' else table1.SEEDS
        for seed in seeds:
            team = {**C.DENSE_TEAM[algo], **table1.reset(algo)}
            for design, spec in designs(algo).items():
                key = {'setting': 'table1', 'seed': seed, 'algo': algo, 'design': design,
                       'leader_radius': spec.get('leader_radius', ''), 'follower_radius': RADIUS}
                out.append((key, {**team, 'seed': seed, 'follower_radius': RADIUS, **measure, **spec}))
    return out


def main():
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    M.run(runs(), KEYS, 'table5_agreement.csv', workers, static=True, extra=['tick_log'])


if __name__ == '__main__':
    main()
