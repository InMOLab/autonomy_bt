"""Section 5.4, second paragraph: the leader's load with larger teams. 02_data/sec54_scaling.csv (run_sec54_scaling.py)
-> 04_results/sec54_scaling.md.

R_f 150, R_L 500, the same arena, teams doubled and quadrupled, seeds 1-20; Leader-as-proxy (hybrid_rules) vs
Leader-as-relay (relay_hold). Per algorithm and team size:
- the Proxy leader's processing per tick and per in-range follower (i.e. per proxy), and a Relay in-range follower's
  processing per tick (one instance of the algorithm, run by the follower itself);
- an in-range follower's processing per tick, Proxy / Relay ("fell to 2-72% of a Relay follower's");
- the team's total processing per tick (leader + all followers), Proxy / Relay, ratio of the means over seeds with a
  paired bootstrap 95% interval ("stayed within 10% of Relay's").
Processing is the execution time of a robot's whole BT tick (perf_counter, single-threaded processes); "alloc" is the
time inside AssignTask decisions only (the allocation algorithm).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _report as R  # noqa: E402
from _load import ALGOS, ratio_of_means_ci, wide  # noqa: E402

KEYS = ['seed', 'algo', 'system', 'leader_radius', 'follower_radius', 'follower_qty', 'task_qty']


def main():
    R.start(__file__)
    w = wide(R.DATA + 'sec54_scaling.csv', KEYS)
    w['team_ms_per_tick'] = w.cpu_leader_ms_per_tick + w.cpu_followers_ms_per_tick
    w['alloc_ms_per_tick'] = w.alloc_leader_ms_per_tick + w.alloc_followers_ms_per_tick
    w['bytes_per_tick'] = w.payload_leader_bytes_per_tick + w.payload_follower_bytes_per_tick

    groups = []
    for algo, name in ALGOS:
        x = w[w.algo == algo]
        for fq in sorted(x.follower_qty.unique(), key=int):
            g = x[x.follower_qty == fq]
            p = g[g.system == 'hybrid_rules'].set_index('seed')
            r = g[g.system == 'relay_hold'].set_index('seed').reindex(p.index)
            groups.append((name, fq, p.task_qty.iloc[0], p, r))

    print('## Section 5.4: the leader\'s load with larger teams (R_f = 150, R_L = 500, 20 seeds)\n')
    print('Processing per tick in ms (mean over seeds). Proxy leader per proxy = the Proxy leader\'s processing per tick '
          '/ mean in-range followers. In-range follower Proxy / Relay and team Proxy / Relay are ratios of the means; '
          'team with a paired bootstrap 95% interval.\n')
    rows, inr, team = [], [], []
    for name, fq, tq, p, r in groups:
        in_ratio = p.cpu_follower_inrange_ms_per_follower_tick.mean() / r.cpu_follower_inrange_ms_per_follower_tick.mean()
        t, lo, hi, _ = ratio_of_means_ci(p.team_ms_per_tick, r.team_ms_per_tick)
        inr.append(in_ratio)
        team.append(t)
        rows.append([name, fq, tq, f'{p.followers_inrange_mean.mean():.1f}', f'{p.cpu_leader_ms_per_tick.mean():.2f}',
                     f'{(p.cpu_leader_ms_per_tick / p.followers_inrange_mean).mean():.3f}',
                     f'{r.cpu_follower_inrange_ms_per_follower_tick.mean():.3f}',
                     f'{p.cpu_follower_inrange_ms_per_follower_tick.mean():.3f}', f'{100 * in_ratio:.0f}%',
                     f'{t:.2f} [{lo:.2f}, {hi:.2f}]'])
    R.table(['Algorithm', 'followers', 'tasks', 'in-range followers (Proxy)', 'Proxy leader ms/tick',
             'Proxy leader ms per proxy', 'Relay in-range follower ms/tick', 'Proxy in-range follower ms/tick',
             'in-range follower Proxy / Relay', 'team ms/tick Proxy / Relay'], rows)
    print(f'\nIn-range follower Proxy / Relay: {100 * min(inr):.0f}-{100 * max(inr):.0f}%. '
          f'Team Proxy / Relay: {min(team):.2f}-{max(team):.2f}.\n')

    print('## Supporting numbers\n')
    print('Per design: completed missions; Leader ms/tick (whole BT tick) and leader alloc ms/tick (AssignTask only); '
          'out-of-range follower ms/tick; team ms/tick; team alloc ms/tick; kB broadcast per tick (compact JSON, '
          '_measure_hooks.encoded_size); travel and completion time, Proxy / Relay ratio of the means.\n')
    rows = []
    for name, fq, tq, p, r in groups:
        for lab, d in (('Proxy', p), ('Relay', r)):
            rows.append([name, fq, tq, lab, f'{int(d.mission_completed.sum())}/{len(d)}',
                         f'{d.cpu_leader_ms_per_tick.mean():.2f}', f'{d.alloc_leader_ms_per_tick.mean():.2f}',
                         f'{d.cpu_follower_outrange_ms_per_follower_tick.mean():.3f}', f'{d.team_ms_per_tick.mean():.2f}',
                         f'{d.alloc_ms_per_tick.mean():.2f}', f'{d.bytes_per_tick.mean() / 1e3:.1f}',
                         f'{p.total_distance_moved.mean() / r.total_distance_moved.mean():.3f}' if lab == 'Proxy' else '',
                         f'{p.mission_completion_time.mean() / r.mission_completion_time.mean():.3f}' if lab == 'Proxy' else ''])
    R.table(['Algorithm', 'followers', 'tasks', 'Design', 'completed', 'leader ms/tick', 'leader alloc ms/tick',
             'out-of-range follower ms/tick', 'team ms/tick', 'team alloc ms/tick', 'kB/tick', 'travel P/R',
             'time P/R'], rows)


if __name__ == '__main__':
    main()
