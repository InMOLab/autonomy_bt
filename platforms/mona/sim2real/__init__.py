"""
sim2real — optional real-robot fidelity layer for MONA ``full_simulation``.

Everything is OFF unless the yaml says::

    sim2real:
      enabled: true               # master switch
      <feature>: {enabled: true|false, ...}

and ``mona.mode`` is ``full_simulation``. With the master switch on, each
feature can still be switched off individually to see its effect; all
features on = closest to the real MONA experiment.

Features (defaults and provenance in ``settings.DEFAULTS``):
    time_base          sim-time clock for generation delay / GRAPE dwell / CSV
    physical_params    MONA speed, acceleration, spin rate (1 px = 1 mm)
    firmware_motion    port of SPACE_MONA_puppet.ino motion logic (G / STOP)
    super_task_dwell   GRAPE convergence dwell measured on the real runs
    keep_heading       keep headings across letters
    heading_drift      open-loop straight driving curves     [needs firmware_motion]
    command_latency    host sees the pose late                [needs firmware_motion]
    whycon_noise       distance_moved creeps while standing still
    body_contact       robots push each other (rigid discs)   [needs firmware_motion]
    ir_avoidance       firmware IR avoid/escape/emergency     [needs firmware_motion]
    battery_model      'legacy' (distance) or 'real_log' (paper experiment)

Host-code hooks: MonaSim (install, wall_clock, _agent_class) and letter_show
Sim (keep_heading) / bt_nodes (clock and dwell). The robot model is a subclass
of the scenario's Agent, so the agent classes themselves are not touched.
"""
from platforms.mona.sim2real.settings import active, enabled_features, is_on
from platforms.mona.sim2real.runtime import install, now, super_task_dwell
from platforms.mona.sim2real.agent_model import agent_class

__all__ = ['active', 'enabled_features', 'is_on', 'install', 'now', 'super_task_dwell', 'agent_class']
