"""
Headless batch runner for the letter_show scenario.

Runs the scenario many times without a window — e.g. Equal vs S-RA over
several seeds with random start positions, the protocol of the paper's
real-robot experiment (8 episodes per method) — and stores every run's
CSVs in its own folder.

Usage (from the autonomy_bt root):

    python scenarios/mona/letter_show/tools/run_batch.py --seeds 1-8 --sim2real on
    python scenarios/mona/letter_show/tools/run_batch.py --seeds 1-8 --sim2real on --jobs 4
    python scenarios/mona/letter_show/tools/run_batch.py --seeds 1-3 --methods sra \
        --sim2real on --set sim2real.ir_avoidance.enabled=false

    # watch one run in the pygame window (same start / seed as in the batch)
    python scenarios/mona/letter_show/tools/run_batch.py --gui --seeds 4 --methods equal
    python scenarios/mona/letter_show/tools/run_batch.py --gui --seeds 4 --methods equal --speed 0

Output:
    <out>/<method>/seed_<NN>/   *_timewise.csv, *_agentwise.csv, *_battery.csv,
                                config yaml, run.log
    <out>/manifest.csv          one row per run (status, sim time, letters, longest
                                time on one letter = stall indicator, wall time)

Per run, in this order:
    method        decision_making.GRAPE.battery_aware (equal → false, sra → true)
    seed          simulation.random_seed
    start=random  agents.fixed_positions / fixed_angles drawn from the seed
                  (same seed → same start for both methods, i.e. paired runs)
    --sim2real    sim2real.enabled (on / off; 'yaml' keeps the file's value)
    --set         any other dotted-path override (value parsed as yaml)

A run ends when the last letter has been drawn, at --max-sim-time
(simulation seconds), or at --max-wall (host seconds), whichever is first.
With --gui (one seed, one method) the run is shown in the pygame window
instead, at simulation.speed_up_factor (or --speed); after the last letter the
window stays open until it is closed (Q / Esc), then the CSVs are saved.
The global ``random`` is seeded with the run seed, so with
``sim2real.time_base`` on a seed reproduces its run exactly. Without
it the generation delay and GRAPE dwell follow the host wall clock, so
headless results then depend on CPU speed.
"""
import argparse
import asyncio
import csv
import datetime
import json
import math
import os
import random
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))
DEFAULT_CONFIG = 'scenarios/mona/letter_show/configs/full_simulation.yaml'
METHODS = {'equal': False, 'sra': True}


# ─── helpers ────────────────────────────────────────────────────────────────

def parse_seeds(text):
    seeds = []
    for part in text.split(','):
        part = part.strip()
        if '-' in part:
            lo, hi = part.split('-', 1)
            seeds.extend(range(int(lo), int(hi) + 1))
        elif part:
            seeds.append(int(part))
    return seeds


def set_path(d, dotted, value):
    keys = dotted.split('.')
    for k in keys[:-1]:
        if not isinstance(d.get(k), dict):
            d[k] = {}
        d = d[k]
    d[keys[-1]] = value


def random_start(cfg, seed):
    """Non-overlapping random start poses inside agents.locations."""
    agents = cfg['agents']
    n = int(agents['quantity'])
    loc = agents['locations']
    body = float(agents.get('body_radius', 40))
    margin = body + 20.0
    min_dist = 2.0 * body + 40.0
    rng = random.Random(seed)
    positions = []
    for _ in range(100000):
        if len(positions) == n:
            break
        p = (rng.uniform(loc['x_min'] + margin, loc['x_max'] - margin),
             rng.uniform(loc['y_min'] + margin, loc['y_max'] - margin))
        if all(math.hypot(p[0] - q[0], p[1] - q[1]) >= min_dist for q in positions):
            positions.append(p)
    if len(positions) < n:
        raise RuntimeError('could not place agents without overlap; enlarge agents.locations')
    angles = [rng.uniform(-math.pi, math.pi) for _ in range(n)]
    return [[round(x, 1), round(y, 1)] for x, y in positions], [round(a, 4) for a in angles]


# ─── one run ────────────────────────────────────────────────────────────────

def setup_run(spec):
    """Load the yaml, apply the run's overrides and build (cfg, sim, runner)."""
    os.chdir(ROOT)
    sys.path.insert(0, ROOT)
    import yaml
    from core.utils import set_config
    set_config(spec['config'])
    from core import utils
    cfg = utils.config

    set_path(cfg, 'decision_making.GRAPE.battery_aware', METHODS[spec['method']])
    cfg['simulation']['random_seed'] = spec['seed']
    if spec['start'] == 'random':
        pos, ang = random_start(cfg, spec['seed'])
        cfg['agents']['fixed_positions'] = pos
        cfg['agents']['fixed_angles'] = ang
    if spec['sim2real'] in ('on', 'off'):
        set_path(cfg, 'sim2real.enabled', spec['sim2real'] == 'on')

    sim_cfg = cfg['simulation']
    sim_cfg['max_simulation_time'] = spec['max_sim_time']
    if spec.get('gui'):
        sim_cfg['rendering_mode'] = 'Screen'
        if spec.get('speed') is not None:
            sim_cfg['speed_up_factor'] = spec['speed']
    else:
        sim_cfg['rendering_mode'] = 'None'
        sim_cfg['bt_visualiser'] = {'enabled': False}
        if isinstance(cfg.get('bt_runner'), dict):
            cfg['bt_runner']['bt_visualiser'] = {'enabled': False}
    save = sim_cfg.setdefault('saving_options', {})
    save.update(output_folder=spec['out_dir'], with_date_subfolder=False, save_gif=False,
                save_timewise_result_csv=True, save_agentwise_result_csv=True,
                save_config_yaml=True)

    for item in spec['set']:
        key, value = item.split('=', 1)
        set_path(cfg, key.strip(), yaml.safe_load(value))

    # GRAPE's mutex tie-break draws from the global `random` (unseeded in the
    # scenario). Seed it so a seed reproduces its run (with sim2real.time_base).
    random.seed(spec['seed'])

    import importlib
    from platforms.pygame.bt_runner import BTRunner
    from platforms.mona import sim2real

    sim = importlib.import_module(cfg['scenario']['environment'] + '.sim.sim').Sim(cfg)
    if not sim2real.is_on('time_base'):
        print('[run_batch] NOTE: sim2real.time_base is off - generation delay and GRAPE '
              'dwell follow the host wall clock, so results depend on CPU speed.', flush=True)
    runner = BTRunner(cfg)
    runner.initialize(sim.agents)
    return cfg, sim, runner


def _last_letter_done(sim):
    return sim.generation_count >= sim.max_generations and sim._all_agents_arrived()


def run_single(spec):
    """Headless run (child process of the batch driver)."""
    cfg, sim, runner = setup_run(spec)
    from platforms.mona import sim2real

    t0 = time.perf_counter()
    status = 'max_sim_time'
    # Longest time spent on one letter (s) — flags runs with a stall
    # (e.g. two robots blocking each other head-on).
    letter = dict(gen=sim.generation_count, start=0.0, longest=0.0)

    async def loop():
        nonlocal status
        while sim.running:
            if not sim.mission_completed:
                await runner.step()
                sim.update_simulation()
                if sim.save_timewise_result_csv:
                    sim.record_timewise_result()
            if sim.generation_count != letter['gen']:
                letter['longest'] = max(letter['longest'], sim.simulation_time - letter['start'])
                letter.update(gen=sim.generation_count, start=sim.simulation_time)
            if sim.mission_completed:
                status = 'mission_completed'
                break
            if _last_letter_done(sim):
                status = 'last_letter_done'
                break
            if time.perf_counter() - t0 > spec['max_wall']:
                status = 'wall_limit'
                break
        sim.close()

    asyncio.run(loop())
    letter['longest'] = max(letter['longest'], sim.simulation_time - letter['start'])
    result = dict(method=spec['method'], seed=spec['seed'], status=status,
                  sim_time=round(sim.simulation_time, 2), letters=sim.generation_count + 1,
                  max_letter_s=round(letter['longest'], 1),
                  wall_s=round(time.perf_counter() - t0, 1), out_dir=spec['out_dir'],
                  sim2real=sim2real.active(), features=' '.join(sim2real.enabled_features()))
    print('RESULT ' + json.dumps(result), flush=True)


def run_gui(spec):
    """One run in the pygame window — same loop as main.py, same setup as the batch."""
    cfg, sim, runner = setup_run(spec)

    bt_viz = cfg.get('bt_runner', {}).get('bt_visualiser', cfg['simulation'].get('bt_visualiser', {}))
    if bt_viz.get('enabled', False) and bt_viz.get('agent_id', 0) < len(sim.agents):
        from threading import Thread
        from platforms.pygame.bt_visualiser import visualise_bt
        agent = sim.agents[bt_viz.get('agent_id', 0)]
        Thread(target=visualise_bt, args=(agent.agent_id, agent.tree), daemon=True).start()

    print(f"[run_batch] GUI: {spec['method']} seed {spec['seed']}  (P pause, Q quit)", flush=True)
    finished = False

    async def loop():
        nonlocal finished
        while sim.running:
            sim.handle_keyboard_events()
            if not sim.game_paused and not sim.mission_completed and not finished:
                await runner.step()
                sim.update_simulation()
                if sim.save_timewise_result_csv:
                    sim.record_timewise_result()
                if _last_letter_done(sim):
                    finished = True
                    print(f'[run_batch] last letter done at sim {sim.simulation_time:.1f} s '
                          '- close the window (Q) to save the CSVs', flush=True)
            sim.render()
            sim.update_display()
            if sim.recording:
                sim.record_screen_frame()
        sim.close()

    asyncio.run(loop())
    print(f"[run_batch] saved to {spec['out_dir']}")


# ─── batch driver ───────────────────────────────────────────────────────────

def launch(spec):
    os.makedirs(spec['out_dir'], exist_ok=True)
    log_path = os.path.join(spec['out_dir'], 'run.log')
    env = dict(os.environ)
    env.setdefault('SDL_VIDEODRIVER', 'dummy')
    env.setdefault('SDL_AUDIODRIVER', 'dummy')
    env['PYTHONIOENCODING'] = 'utf-8'   # child output goes to a pipe (cp949 consoles)
    with open(log_path, 'w', encoding='utf-8') as log:
        proc = subprocess.run([sys.executable, os.path.abspath(__file__), '--_run', json.dumps(spec)],
                              cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True, encoding='utf-8', errors='replace')
        log.write(proc.stdout)
    for line in reversed(proc.stdout.splitlines()):
        if line.startswith('RESULT '):
            return json.loads(line[len('RESULT '):])
    return dict(method=spec['method'], seed=spec['seed'], status=f'error (exit {proc.returncode})',
                sim_time='', letters='', max_letter_s='', wall_s='', out_dir=spec['out_dir'],
                sim2real='', features='')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--config', default=DEFAULT_CONFIG, help='scenario yaml (default: %(default)s)')
    ap.add_argument('--seeds', default='1-8', help="e.g. '1-8' or '1,3,5' (default: %(default)s)")
    ap.add_argument('--methods', default='equal,sra', help='comma list of equal, sra (default: %(default)s)')
    ap.add_argument('--start', choices=['random', 'fixed'], default='random',
                    help='random start poses from the seed, or the yaml fixed_positions (default: %(default)s)')
    ap.add_argument('--sim2real', choices=['on', 'off', 'yaml'], default='yaml',
                    help='override sim2real.enabled (default: keep the yaml value)')
    ap.add_argument('--set', action='append', default=[], metavar='KEY=VALUE',
                    help='dotted-path config override, repeatable (e.g. sim2real.whycon_noise.enabled=false)')
    ap.add_argument('--max-sim-time', type=float, default=900.0, help='simulation seconds per run (default: %(default)s)')
    ap.add_argument('--max-wall', type=float, default=3600.0, help='host seconds per run (default: %(default)s)')
    ap.add_argument('--jobs', type=int, default=1, help='parallel runs (default: %(default)s)')
    ap.add_argument('--out', default=None, help='output folder (default: output/batch_<timestamp>)')
    ap.add_argument('--gui', action='store_true',
                    help='show ONE run (one seed, one method) in the pygame window')
    ap.add_argument('--speed', type=float, default=None,
                    help='with --gui: simulation.speed_up_factor (0 = as fast as possible; default: yaml)')
    ap.add_argument('--_run', help=argparse.SUPPRESS)
    args = ap.parse_args()

    if args._run:
        run_single(json.loads(args._run))
        return

    methods = [m.strip() for m in args.methods.split(',') if m.strip()]
    for m in methods:
        if m not in METHODS:
            ap.error(f"unknown method '{m}' (choose from {', '.join(METHODS)})")
    seeds = parse_seeds(args.seeds)
    stamp = datetime.datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
    out = args.out or os.path.join('output', ('gui_' if args.gui else 'batch_') + stamp)
    out = os.path.abspath(os.path.join(ROOT, out))

    specs = [dict(config=args.config, method=m, seed=s, start=args.start, sim2real=args.sim2real,
                  set=args.set, max_sim_time=args.max_sim_time, max_wall=args.max_wall,
                  out_dir=os.path.join(out, m, f'seed_{s:02d}'), gui=args.gui, speed=args.speed)
             for s in seeds for m in methods]

    if args.gui:
        if len(specs) != 1:
            ap.error('--gui shows one run: give one seed and one method, e.g. --seeds 4 --methods equal')
        os.makedirs(specs[0]['out_dir'], exist_ok=True)
        run_gui(specs[0])
        return
    print(f'[run_batch] {len(specs)} runs -> {out}  (jobs={args.jobs})', flush=True)

    rows = []
    with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        for res in pool.map(launch, specs):
            rows.append(res)
            print(f"  {res['method']:5s} seed {res['seed']:>3}  {res['status']:18s} "
                  f"sim {res['sim_time']}s  letters {res['letters']}  longest letter {res['max_letter_s']}s  "
                  f"wall {res['wall_s']}s", flush=True)

    manifest = os.path.join(out, 'manifest.csv')
    with open(manifest, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f'[run_batch] manifest: {manifest}')


if __name__ == '__main__':
    main()
