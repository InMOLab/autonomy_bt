"""Section 5.4, last paragraph: robustness of Leader-as-proxy under link impairments.

Dynamic, Leader-as-proxy with both rules (hybrid_rules), R_L 500, R_f 150, seeds 1-50, CBBA / GRAPE / Hungarian with
the teams of common.team_of (as Figure 3). Conditions (`condition` column; options of _run_single.py):
    none                          no impairment (the paper's dynamic setting)
    jitter3 / jitter5 / jitter10  delay_max 3 / 5 / 10: unpredictable delay, uniform on {0..D} ticks, order kept
    loss10 / loss20 / loss30      loss_p 0.1 / 0.2 / 0.3: independent message loss on every link
    burst10 / burst20 / burst30   burst p_bg 0.1 (mean outage 10 ticks), p_gb 0.011 / 0.025 / 0.043: intermittent
                                  links with 10 / 20 / 30% average loss
Only Leader-as-proxy: the question is how robust it is, not how it compares with other designs.

Run from autonomy_bt/ (resumable):
  python scenarios/pygame/features/cen_wrapper/experiments/01_scripts/run_sec54_robustness.py [workers] [conditions...]
Output: 02_data/sec54_robustness.csv
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

SEEDS = range(1, 51)
SYSTEM, RL, RF = 'hybrid_rules', 500, 150
KEYS = ['seed', 'algo', 'system', 'leader_radius', 'follower_radius', 'condition']
CONDITIONS = {
    'none': {},
    'jitter3': {'delay_max': 3}, 'jitter5': {'delay_max': 5}, 'jitter10': {'delay_max': 10},
    'loss10': {'loss_p': 0.1}, 'loss20': {'loss_p': 0.2}, 'loss30': {'loss_p': 0.3},
    'burst10': {'burst': {'p_gb': 0.011, 'p_bg': 0.1}},
    'burst20': {'burst': {'p_gb': 0.025, 'p_bg': 0.1}},
    'burst30': {'burst': {'p_gb': 0.043, 'p_bg': 0.1}},
}
C.long_timeout()


def runs(conditions):
    out = []
    for cond in conditions:
        for seed in SEEDS:
            for algo in ('cbba', 'hungarian', 'grape'):
                spec = {'yaml': C.dynamic_yaml(SYSTEM, algo), 'seed': seed,
                        'max_ticks': C.MAX_TICKS[algo], 'leader_radius': RL, 'follower_radius': RF,
                        **C.team_of(algo), **C.dynamic_bts(SYSTEM, algo), **CONDITIONS[cond]}
                out.append(({'seed': seed, 'algo': algo, 'system': SYSTEM, 'leader_radius': RL,
                             'follower_radius': RF, 'condition': cond}, spec))
    return out


def main():
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 14
    conditions = sys.argv[2:] or list(CONDITIONS)
    for c in conditions:
        assert c in CONDITIONS, c
    C.run_campaign(runs(conditions), KEYS, 'sec54_robustness.csv', workers=workers)


if __name__ == '__main__':
    main()
