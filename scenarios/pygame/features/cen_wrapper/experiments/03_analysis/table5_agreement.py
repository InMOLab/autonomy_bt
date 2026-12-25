"""Table 5: agreement with several proxy rounds per tick. 02_data/table5_agreement.csv (run_table5_agreement.py)
-> 04_results/table5_agreement.md.

Per algorithm and design (the static setting of Table 1):
- Broadcasts: ticks until the final allocation (last_change_tick), mean over the seeds;
- Leader ms/tick: the leader's allocation time per tick over ticks 1..t_f, mean over all ticks of all seeds;
- Time (s): time to agreement with a 100 ms tick that is extended when computation takes longer,
      T(P) = sum over ticks t <= t_f of max(P, leader_ms(t), max_follower_ms(t)),  P = 100 ms,
  i.e. robots compute in parallel and a tick lasts at least P; mean over the seeds.
Times are perf_counter times of the allocation call (AssignTask decide) on the experiment computer (Python, one
thread per run); they compare designs, they do not predict robot hardware.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _report as R  # noqa: E402
from _load import ALGOS, t_ci, wide  # noqa: E402

KEYS = ['setting', 'seed', 'algo', 'design', 'leader_radius', 'follower_radius']
PROXY = ['proxy K=1', 'proxy K=5', 'proxy K=10', 'proxy K=15']
DESIGNS = PROXY + ['relay']
HEAD = ['1', '5', '10', '15', 'Relay']
PERIOD = 100.0
PERIODS = [0, 10, 50, 100, 200, 500, 1000]


def T(crit, periods):
    """Time to agreement (ms) for each period: sum over ticks of max(P, critical computation of the tick)."""
    if len(crit) == 0:
        return np.zeros(len(periods))
    return np.maximum(np.asarray(periods, float)[:, None], crit[None, :]).sum(axis=1)


def per_design(d):
    """Per-tick series of every seed: leader times, critical times, T(P) per seed, total allocation time per seed."""
    leader_ticks, crit_ticks, Ts, totals = [], [], [], []
    for _, r in d.iterrows():
        log = json.loads(r['tick_log']) if isinstance(r.get('tick_log'), str) and r['tick_log'] else None
        if log is None:
            continue
        L, F, S = (np.asarray(log[k], float) for k in ('L', 'Fmax', 'Fsum'))
        crit = np.maximum(L, F)
        leader_ticks += list(L)
        crit_ticks += list(crit)
        Ts.append(T(crit, PERIODS))
        totals.append(L.sum() + S.sum())
    return np.array(leader_ticks), np.array(crit_ticks), np.array(Ts), np.array(totals)


def main():
    R.start(__file__)
    w = wide(R.DATA + 'table5_agreement.csv', KEYS)
    w = w[w.design.isin(DESIGNS)]
    stats_of = {}
    for algo, _ in ALGOS:
        x = w[w.algo == algo]
        for design in DESIGNS:
            d = x[x.design == design].set_index('seed')
            stats_of[algo, design] = (d,) + per_design(d)

    print('## Table 5: Agreement with several proxy rounds per tick.\n')
    print('Setting of Table 1 (R_L = R_f = 500); means over 50 seeds per algorithm. Broadcasts are the ticks until the '
          'final allocation, and leader ms/tick is the leader\'s allocation time per tick until then. Time to agreement '
          'assumes a 100 ms tick, extended when computation takes longer.\n')
    rows = []
    for algo, name in ALGOS:
        b, lm, tm = [name, 'Broadcasts'], ['', 'Leader ms/tick'], ['', 'Time (s)']
        for design in DESIGNS:
            d, lt, ct, Ts, _ = stats_of[algo, design]
            b.append(f'{d.last_change_tick.mean():.1f}')
            lm.append('--' if design == 'relay' else f'{lt.mean():.1f}')
            tm.append(f'{Ts[:, PERIODS.index(PERIOD)].mean() / 1000:.2f}')
        rows += [b, lm, tm]
    R.table(['Algorithm', 'Measure'] + HEAD, rows)

    print('\n## Supporting numbers\n')
    print('Per design: converged runs; broadcasts, mean [95% t-interval]; leader and critical (max of leader and slowest '
          'follower) allocation time per tick over ticks 1..t_f, mean / p95 / max in ms; T(P) in seconds for other tick '
          'lengths P; total allocation time to t_f (leader + all followers), ms; final allocation compared with K=1 '
          '(same allocation, team utility / K=1), mean final conflicts and unclaimed tasks.\n')
    for algo, name in ALGOS:
        ref = stats_of[algo, 'proxy K=1'][0]
        rows = []
        for design in DESIGNS:
            d, lt, ct, Ts, totals = stats_of[algo, design]
            m, lo, hi = t_ci(d.last_change_tick)
            same = int((d.allocation == ref.allocation.reindex(d.index)).sum())
            util = (d.team_utility / ref.team_utility.reindex(d.index)).mean()
            rows.append([design, f'{int(d.converged.sum())}/{len(d)}', f'{m:.1f} [{lo:.1f}, {hi:.1f}]',
                         f'{lt.mean():.1f} / {np.percentile(lt, 95):.1f} / {lt.max():.1f}' if lt.any() else '0',
                         f'{ct.mean():.1f} / {np.percentile(ct, 95):.1f} / {ct.max():.1f}']
                        + [f'{v / 1000:.2f}' for v in Ts.mean(axis=0)]
                        + [f'{totals.mean():.0f}', f'{same}/{len(d)}', f'{util:.3f}',
                           f'{d.overclaimed.mean():.2f}', f'{d.unclaimed.mean():.2f}'])
        print(f'### {name}\n')
        R.table(['Design', 'converged', 'broadcasts', 'leader ms/tick mean/p95/max', 'critical ms/tick mean/p95/max']
                + [f'T({p} ms) s' for p in PERIODS]
                + ['total ms', 'same alloc. as K=1', 'utility / K=1', 'conflicts', 'unclaimed'], rows)
        relay_T = stats_of[algo, 'relay'][3][:, PERIODS.index(PERIOD)].mean()
        ratios = ', '.join(f'{design}: {stats_of[algo, design][3][:, PERIODS.index(PERIOD)].mean() / relay_T:.2f}'
                           for design in PROXY)
        print(f'\nTime to agreement (100 ms tick) / Relay: {ratios}\n')


if __name__ == '__main__':
    main()
