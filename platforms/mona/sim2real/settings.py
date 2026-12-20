"""
sim2real settings — yaml ``sim2real:`` block merged over ``DEFAULTS``.

The block is read lazily from ``core.utils.config`` (so it works no matter
when this module is imported) and cached for the rest of the process.

Activation rules
----------------
* ``sim2real.enabled`` is the master switch (default ``false``).
* The layer only activates in ``mona.mode: full_simulation``; in puppet /
  p2p / offboard the real robot (or real comm) already provides the
  behaviour, so every feature reports off.
* Each feature has its own ``enabled`` flag. With the master switch on,
  features default to on — "everything on" is the closest match to the
  real MONA experiment.
* Some features model the physical robot and therefore only work together
  with ``firmware_motion`` (see ``REQUIRES``).

Units: 1 px = 1 mm (the 40 px MONA body radius matches the ~80 mm robot in
the experiment video), seconds, radians unless the key says otherwise.
"""
import copy

from core import utils


DEFAULTS = {
    # (1) Generation delay, GRAPE dwell and the CSV ``wall_clock`` column use
    #     simulation time, so results no longer depend on host CPU speed or
    #     rendering mode.
    'time_base': {'enabled': True},

    # (2) MONA motion parameters (replace agents.max_speed / max_accel /
    #     max_angular_speed for every agent).
    'physical_params': {
        'enabled': True,
        'max_speed': 75.0,                 # px/s  — real cruise: median peak 76, p50 66 / p90 79
        'speed_spread': 5.0,               # px/s  — std of per-robot cruise speed (real per-robot
                                           #         cruise p10/p50/p90 = 66 / 73 / 79)
        'max_accel': 400.0,                # px/s² — real: ~0.2 s to reach 80 % of cruise (150–200
                                           #         was tried: worse episode durations)
        'spin_rate': 1.3,                  # rad/s — ESTIMATE from TURN_SPD 110 vs FWD_SPD 140 and
                                           #         an ~81.5 mm wheel base (PULSES_PER_DEGREE); measure
    },

    # (3) Port of SPACE_MONA_puppet.ino motion logic (G <angle> <dist> / STOP).
    'firmware_motion': {
        'enabled': True,
        'deadband_deg': 10.0,        # ROTATION_DEADBAND_DEG: |angle| ≤ this → drive without turning
        'retarget_gate_mm': 75.0,    # UPDATE_THRESHOLD_PULSES 1350 / PULSES_PER_MM 18
        'min_cmd_mm': 10.0,          # MIN_DIST_MM: shorter G commands are ignored
    },

    # (4) GRAPE convergence dwell (tasks.super_task_dwell_seconds override).
    'super_task_dwell': {
        'enabled': True,
        'seconds': 4.0,              # measured on the experiment video (R_GRAPE_5th.mp4)
    },

    # (5) Keep each robot's heading when the next letter is generated
    #     (the legacy sim resets it to 0 rad).
    'keep_heading': {'enabled': True},

    # Open-loop straight driving curves slightly (wheel mismatch / slip).
    # Per-robot constant bias + random walk, applied per distance driven.
    'heading_drift': {
        'enabled': True,
        'bias_std_deg_per_100mm': 2.0,       # ESTIMATE — tune to the real re-turn count
        'walk_std_deg_per_sqrt100mm': 1.0,   # ESTIMATE
    },

    # The host sees the robot pose late (WhyCon camera + processing + UDP).
    # Causes STOP overshoot on arrival and turn overshoot past the deadband.
    'command_latency': {
        'enabled': True,
        'latency_s': 0.1,            # ESTIMATE — ~7.5 px arrival overshoot at 75 px/s
    },

    # WhyCon measurement noise.
    'whycon_noise': {
        'enabled': True,
        'idle_drift_px_per_s': 0.3,  # distance_moved creep while standing still (measured)
    },

    # Robots are rigid discs: overlapping robots push each other apart (the
    # experiment video shows MONAs touching and shoving each other).
    'body_contact': {'enabled': True},

    # Firmware IR avoidance: AVOID / ESCAPING / EMERGENCY state machine.
    'ir_avoidance': {
        'enabled': True,
        'range_mm': 0.0,             # ESTIMATE — edge-to-edge gap at which a sensor reads TH. The video
                                     # shows MONAs touching, so other robots are detected at contact.
                                     # With body_contact on, 0 mm finished 15/16 runs in 545–637 s
                                     # (real: 16/16, 522–730 s); 10 mm stalled in 13/16.
        'sensor_angles_deg': [-90.0, -45.0, 0.0, 45.0, 90.0],  # r1..r5, left → right (ESTIMATE)
        'half_fov_deg': 15.0,        # ESTIMATE
        'threshold': 100,            # TH / TH_OUTER
        'delta': 15,                 # DELTA (r2 vs r4 tie band)
        'escaping_s': 0.5,           # ESCAPING_MS
        'back_s': 0.12,              # BACK_MS
        'emergency_spin_s': 1.2,     # EMERGENCY_SPIN_MS
        'emergency_spin_ratio': 200.0 / 110.0,  # EMERGENCY_SPIN_SPD / TURN_SPD
        'osc_window_s': 1.2,         # OSCILLATION_WINDOW_MS
        'osc_count': 4,              # OSCILLATION_COUNT_THRESHOLD
    },

    # Battery value fed to S-RA.
    #   legacy   : 3 % per 1000 px of distance_moved (letter_show Agent; the
    #              paper's "consumption ∝ distance" model). Same as disabled.
    #   real_log : the measurement chain used in the paper experiment
    #              (space-simulator-mona-fairlab, FOR_KAIST_FAIR_LAB):
    #              voltage % → EMA (firmware, idle-only, every 0.5 s) →
    #              "%.1f" → host keeps the largest drop since the first packet.
    'battery_model': {
        'enabled': True,
        'mode': 'real_log',
        # Fitted by replaying each real robot-episode's idle pattern (16 episodes,
        # share/fig7/raw_data) through this chain. Target → fit:
        #   logged drop 0.70 → 0.68 %/min, robot-to-robot std 0.11 → 0.11,
        #   0.1 / 0.2 % steps 89 / 10 % → 88 / 12 %, corr(drop, distance) 0.10 → ~0.0
        'true_drain_per_min': 0.68,    # time-proportional drain of the measured value
        'drain_spread_per_min': 0.08,  # robot-to-robot std of that drain
        'raw_noise_std': 0.8,          # % — per-reading noise before the EMA
        'ema_alpha': 0.1,              # EMA_ALPHA
        'send_interval_s': 0.5,        # BATT_INTERVAL_MS
        'idle_settle_s': 1.0,          # IDLE_SETTLE_MS
        'quantum': 0.1,                # "%.1f" in the UDP payload
    },
}

# Features that are part of the physical-robot model.
REQUIRES = {
    'heading_drift': 'firmware_motion',
    'command_latency': 'firmware_motion',
    'body_contact': 'firmware_motion',
    'ir_avoidance': 'firmware_motion',
}

_cache = None


def _load():
    cfg = utils.config or {}
    user = cfg.get('sim2real') or {}
    mode = (cfg.get('mona') or {}).get('mode', 'full_simulation')
    master = bool(user.get('enabled', False)) and mode == 'full_simulation'

    for key in user:
        if key != 'enabled' and key not in DEFAULTS:
            print(f"[sim2real] WARNING: unknown key 'sim2real.{key}' ignored "
                  f"(valid: {', '.join(DEFAULTS)})")

    features = {}
    for name, default in DEFAULTS.items():
        merged = copy.deepcopy(default)
        override = user.get(name)
        if isinstance(override, dict):
            merged.update(override)
        elif isinstance(override, bool):
            merged['enabled'] = override
        features[name] = merged
    return master, features


def _get():
    global _cache
    if _cache is None:
        _cache = _load()
    return _cache


def active():
    """Master switch (and full_simulation mode)."""
    return _get()[0]


def is_on(name):
    master, features = _get()
    if not master or not features[name].get('enabled', False):
        return False
    required = REQUIRES.get(name)
    return required is None or bool(features[required].get('enabled', False))


def params(name):
    return _get()[1][name]


def enabled_features():
    return [name for name in DEFAULTS if is_on(name)]
