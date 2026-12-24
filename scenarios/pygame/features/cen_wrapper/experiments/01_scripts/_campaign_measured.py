"""Campaign driver for runs with the measurements of _measure_hooks.py (Table 5 and the team-size test of Section 5.4).

The driver of _campaign.py (parallel, resumable, long-format CSV in 02_data/), with every run started through
_run_measured.py, so the CSV holds the runner's metrics plus the measured ones. Each invocation also appends the code
version, interpreter and package versions to 02_data/<csv name>.provenance.jsonl. Use from a run_*.py script:

    import _campaign_measured as M
    M.run(runs, keys, 'table5_agreement.csv', workers=10, static=True, extra=['tick_log'])
"""
import datetime
import json
import os
import platform
import subprocess
import sys

os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import _campaign  # noqa: E402
import common as C  # noqa: E402

RUN_MEASURED = os.path.join(HERE, '_run_measured.py')


def run_single(spec, timeout=3600, runner=None):
    timeout = max(timeout or 0, 3600)   # _campaign passes 900 s; large teams can take longer
    env = dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', PYTHONIOENCODING='utf-8',
               OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1')
    out = subprocess.run([sys.executable, RUN_MEASURED, runner or _campaign.RUN_SINGLE, json.dumps(spec)],
                         capture_output=True, text=True, timeout=timeout, encoding='utf-8', errors='replace', env=env)
    result = extra = None
    for line in (out.stdout or '').splitlines():
        if line.startswith('RESULT_JSON:'):
            result = json.loads(line[len('RESULT_JSON:'):])
        elif line.startswith('RESULT_EXTRA:'):
            extra = json.loads(line[len('RESULT_EXTRA:'):])
    if result is None:
        return {'error': (out.stderr or '')[-1500:]}
    result.update(extra or {})
    return result


def _git(*args):
    out = subprocess.run(['git', *args], capture_output=True, text=True, encoding='utf-8', errors='replace')
    return out.stdout.strip()


def _provenance(csv_name):
    import numpy, pandas, pygame, scipy
    record = {
        'started': datetime.datetime.now().astimezone().isoformat(timespec='seconds'),
        'argv': sys.argv,
        'git_head': _git('rev-parse', 'HEAD'), 'git_status_tracked': _git('status', '--porcelain', '--untracked-files=no'),
        'python': sys.version, 'platform': platform.platform(), 'cpu_count': os.cpu_count(),
        'packages': {'numpy': numpy.__version__, 'pandas': pandas.__version__, 'pygame': pygame.version.ver,
                     'scipy': scipy.__version__},
    }
    os.makedirs(_campaign.DATA_DIR, exist_ok=True)
    path = os.path.join(_campaign.DATA_DIR, os.path.splitext(csv_name)[0] + '.provenance.jsonl')
    with open(path, 'a', encoding='utf-8') as f:
        f.write(json.dumps(record) + '\n')


DYNAMIC_EXTRA = ['payload_leader_bytes_per_tick', 'payload_follower_bytes_per_tick', 'payload_total_bytes_est',
                 'cpu_leader_ms_per_tick', 'cpu_followers_ms_per_tick', 'cpu_follower_inrange_ms_per_follower_tick',
                 'cpu_follower_outrange_ms_per_follower_tick', 'followers_inrange_mean', 'alloc_leader_ms_per_tick',
                 'alloc_followers_ms_per_tick', 'alloc_leader_calls_per_tick', 'alloc_followers_calls_per_tick',
                 'wrapper_rounds_mean', 'wrapper_rounds_max']
STATIC_EXTRA = [f'{name}_{when}' for name in ('payload_bytes', 'cpu_leader_ms', 'cpu_followers_ms', 'alloc_leader_ms',
                                              'alloc_followers_ms', 'wrapper_rounds')
                for when in ('to_convergence', 'total')] + ['wrapper_rounds_mean', 'wrapper_rounds_max']


def run(runs, keys, csv_name, workers, static=False, extra=None):
    """Run (key, spec) pairs; the CSV holds the runner's metrics plus the measured ones (and `extra`)."""
    _provenance(csv_name)
    _campaign.run_single = run_single
    metrics = (C.STATIC_METRICS + STATIC_EXTRA) if static else (_campaign.METRICS + DYNAMIC_EXTRA)
    metrics = metrics + list(extra or [])
    return _campaign.run_campaign(runs, keys, csv_name, workers=workers,
                                  runner=C.RUN_STATIC if static else _campaign.RUN_SINGLE, metrics=metrics)
