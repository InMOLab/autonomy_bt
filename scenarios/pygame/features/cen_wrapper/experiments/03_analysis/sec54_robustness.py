"""Section 5.4, last paragraph: robustness of Leader-as-proxy under link impairments. 02_data/sec54_robustness.csv
(run_sec54_robustness.py) -> 04_results/sec54_robustness.md.

For each algorithm x condition (Leader-as-proxy, R_L 500, R_f 150, seeds 1-50):
- missions completed out of 50; mean travel and completion time; mean dup_tick_fraction; runs with chattering
  (chattering_episodes > 0) and their crossings;
- change from `none`: per-seed ratio to the `none` run of the same seed, mean with a paired 95% t-interval
  (travel on all seeds; completion time on seeds completed under both).
"""
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _report as R  # noqa: E402

ORDER = ['none', 'jitter3', 'jitter5', 'jitter10', 'loss10', 'loss20', 'loss30', 'burst10', 'burst20', 'burst30']
ALGOS = ['hungarian', 'cbba', 'grape']
LABEL = {'hungarian': 'Hungarian', 'cbba': 'CBBA', 'grape': 'GRAPE'}
DESC = {'none': 'no impairment', 'jitter3': 'delay U{0..3}', 'jitter5': 'delay U{0..5}', 'jitter10': 'delay U{0..10}',
        'loss10': 'loss 10%', 'loss20': 'loss 20%', 'loss30': 'loss 30%',
        'burst10': 'burst, 10% avg loss', 'burst20': 'burst, 20% avg loss', 'burst30': 'burst, 30% avg loss'}


def ratio_ci(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if len(x) < 2:
        return f'{x.mean():.3f}' if len(x) else '--'
    m, se = x.mean(), x.std(ddof=1) / np.sqrt(len(x))
    h = stats.t.ppf(0.975, len(x) - 1) * se
    return f'{m:.3f} [{m - h:.3f}, {m + h:.3f}]'


def main():
    R.start(__file__)
    df = pd.read_csv(R.DATA + 'sec54_robustness.csv')
    w = df.pivot_table(index=['algo', 'condition', 'seed'], columns='metric_name', values='value', aggfunc='first')
    w = w.reset_index()
    for c in ['total_distance_moved', 'mission_completion_time', 'dup_tick_fraction', 'chattering_episodes',
              'chattering_crossings', 'range_crossings']:
        w[c] = pd.to_numeric(w[c], errors='coerce')
    w['done'] = w['mission_completed'].astype(str).str.lower().isin(['true', '1', '1.0'])

    print('# Leader-as-proxy robustness under link impairments\n')
    print('Dynamic missions, Leader-as-proxy (both chattering rules), R_L 500, R_f 150, seeds 1-50. '
          'Conditions: unpredictable delay d ~ U{0..D} per link and tick with the order kept on each link (jitterD); '
          'independent loss on every link incl. leader links (lossP); Gilbert-Elliott intermittent links, mean outage '
          '10 ticks, P% average loss (burstP). Ratios are per-seed means relative to the same seed under `none`, with '
          'paired 95% t-intervals; time uses seeds completed under both.\n')
    for algo in ALGOS:
        a = w[w.algo == algo]
        base = a[a.condition == 'none'].set_index('seed')
        print(f'## {LABEL[algo]}\n')
        rows = []
        for cond in ORDER:
            c = a[a.condition == cond].set_index('seed')
            if c.empty:
                continue
            seeds = c.index.intersection(base.index)
            tr = c.loc[seeds, 'total_distance_moved'] / base.loc[seeds, 'total_distance_moved']
            both = [s for s in seeds if c.loc[s, 'done'] and base.loc[s, 'done']]
            tm = c.loc[both, 'mission_completion_time'] / base.loc[both, 'mission_completion_time']
            chat = c[c.chattering_episodes > 0]
            rows.append([cond, DESC[cond], f'{int(c.done.sum())}/{len(c)}',
                         f'{c.total_distance_moved.mean():.0f}', f'{c.loc[c.done, "mission_completion_time"].mean():.0f}',
                         f'{c.dup_tick_fraction.mean():.3f}',
                         f'{len(chat)} ({int(chat.chattering_crossings.sum())})',
                         '--' if cond == 'none' else ratio_ci(tr),
                         '--' if cond == 'none' else ratio_ci(tm)])
        R.table(['condition', 'impairment', 'completed', 'travel', 'time (completed)', 'dup fraction',
                 'chattering runs (crossings)', 'travel / none', 'time / none'], rows)
        print()


if __name__ == '__main__':
    main()
