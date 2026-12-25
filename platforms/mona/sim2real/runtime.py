"""
sim2real runtime — the running Sim, the experiment clock and small helpers
used by host code (BT nodes, scenario Sim).
"""
import time

from core import utils
from platforms.mona.sim2real.settings import active, enabled_features, is_on, params

_sim = None


def install(sim):
    """Register the running Sim. Called by ``MonaSim.__init__`` before agents exist."""
    global _sim
    _sim = sim
    if active():
        print(f"[sim2real] ON: {', '.join(enabled_features()) or '(all features disabled)'}")


def agents():
    return (_sim.agents or []) if _sim is not None else []


def sim_time():
    return _sim.simulation_time if _sim is not None else 0.0


def now():
    """Clock for host-side latches (e.g. the GRAPE dwell).

    ``time.time()`` exactly as before unless ``time_base`` is on, in which
    case simulation time is used.
    """
    if _sim is not None and is_on('time_base'):
        return _sim.simulation_time
    return time.time()


def super_task_dwell(default):
    """GRAPE convergence dwell (s): the sim2real value when enabled, else ``default``."""
    if is_on('super_task_dwell'):
        return float(params('super_task_dwell')['seconds'])
    return default


def base_seed():
    """Integer derived from ``simulation.random_seed`` (0 when unseeded)."""
    seed = ((utils.config or {}).get('simulation') or {}).get('random_seed', None)
    try:
        return int(seed)
    except (TypeError, ValueError):
        return 0
