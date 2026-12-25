"""Section 5.4, second paragraph: the leader's load with larger teams, Leader-as-proxy vs Leader-as-relay.

Dynamic runs with the specification of run_table3_table4_dynamic.py at R_f 150, R_L 500, in the same arena, with the
team doubled and quadrupled: Hungarian 15 / 30 / 60 followers with as many tasks, CBBA 15 / 30 / 60 followers with
60 / 120 / 240 tasks, GRAPE 40 / 80 / 160 followers with 10 / 20 / 40 tasks; seeds 1-20. Designs (`system` column):
hybrid_rules (Leader-as-proxy) and relay_hold (Leader-as-relay). Measurements of _measure_hooks.py: `cost` (execution
time of every robot's BT tick and of every AssignTask decision, by role and by whether a follower is within the
leader's range) and `payload`.
Timing: the times are the runs' own execution times, so use fewer workers than cores (default 12).

Run from autonomy_bt/ (resumable):
  python scenarios/pygame/features/cen_wrapper/experiments/01_scripts/run_sec54_scaling.py [workers]
Output: 02_data/sec54_scaling.csv
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _campaign_measured as M  # noqa: E402
import common as C  # noqa: E402

KEYS = ['seed', 'algo', 'system', 'leader_radius', 'follower_radius', 'follower_qty', 'task_qty']
SYSTEMS = ('hybrid_rules', 'relay_hold')
MEASURE = {'cost': 1, 'payload': 1}
RF, RL = 150, 500
SCALING = {'hungarian': [(15, 15), (30, 30), (60, 60)], 'grape': [(40, 10), (80, 20), (160, 40)],
           'cbba': [(15, 60), (30, 120), (60, 240)]}   # (followers, tasks)


def spec_of(system, algo, seed, team):
    spec = {'yaml': C.dynamic_yaml(system, algo), 'seed': seed, 'max_ticks': C.MAX_TICKS[algo], 'leader_radius': RL,
            'follower_radius': RF, **C.team_of(algo), **C.dynamic_bts(system, algo), **MEASURE}
    spec['follower_qty'], spec['task_qty'] = team
    return spec


def runs():
    out = []
    for seed in range(1, 21):
        for algo, teams in SCALING.items():
            for team in teams:
                for system in SYSTEMS:
                    out.append(({'seed': seed, 'algo': algo, 'system': system, 'leader_radius': RL,
                                 'follower_radius': RF, 'follower_qty': team[0], 'task_qty': team[1]},
                                spec_of(system, algo, seed, team)))
    return out


def main():
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    M.run(runs(), KEYS, 'sec54_scaling.csv', workers)


if __name__ == '__main__':
    main()
