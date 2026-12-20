"""
Battery models for sim2real.

``legacy`` keeps the scenario's own distance-based drain.

``real_log`` reproduces how the battery value was produced in the paper's
real-robot experiment (space-simulator-mona-fairlab, branch
FOR_KAIST_FAIR_LAB, ``scenarios/features/mona/puppet/sim/agent.py``):

    firmware (SPACE_MONA_puppet.ino send_battery):
        raw  = voltage-based battery %      (here: true level + noise)
        ema  = 0.1 * raw + 0.9 * ema        (only while IDLE ≥ 1 s, every 0.5 s)
        send "%.1f" % ema
    host (Agent.update):
        base     = first received value
        max_drop = max(max_drop, base - received)
        battery  = initial_battery - max_drop

In the 16 real episodes the logged value falls roughly linearly in *time*
(~0.7 %/min) and is uncorrelated with the distance driven. Fitting this
chain to them gives a time-proportional drain of 0.68 %/min plus 0.8 %
reading noise; the ``max()`` ratchet adds only a few tenths of a percent
per episode (it keeps downward noise excursions).
"""
import random

from platforms.mona.sim2real import runtime
from platforms.mona.sim2real.settings import is_on, params


def make_battery_model(agent):
    """Return a battery model object, or ``None`` to keep the legacy drain."""
    if not is_on('battery_model') or not hasattr(agent, 'battery'):
        return None
    p = params('battery_model')
    mode = p.get('mode', 'real_log')
    if mode == 'legacy':
        return None
    if mode != 'real_log':
        raise ValueError(f"[sim2real] battery_model.mode must be 'legacy' or 'real_log', got {mode!r}")
    rng = random.Random(runtime.base_seed() * 7919 + int(agent.agent_id) * 104729 + 911)
    return RealLogBattery(agent.battery, p, rng)


class RealLogBattery:
    def __init__(self, initial_battery, p, rng):
        self.initial = float(initial_battery)
        self.rng = rng
        self.drain_per_s = max(0.0, rng.gauss(float(p['true_drain_per_min']),
                                              float(p['drain_spread_per_min']))) / 60.0
        self.noise = float(p['raw_noise_std'])
        self.alpha = float(p['ema_alpha'])
        self.interval = float(p['send_interval_s'])
        self.settle = float(p['idle_settle_s'])
        self.quantum = float(p['quantum'])

        self.ema = None
        self.base = None
        self.max_drop = 0.0
        self.next_send = 0.0

    def update(self, t, idle_seconds):
        """Advance to time ``t`` (s); ``idle_seconds`` = time since the robot stopped."""
        while t >= self.next_send:
            send_t = self.next_send
            self.next_send += self.interval
            if idle_seconds < self.settle:
                continue
            raw = 100.0 - self.drain_per_s * send_t + self.rng.gauss(0.0, self.noise)
            self.ema = raw if self.ema is None else self.alpha * raw + (1.0 - self.alpha) * self.ema
            received = round(self.ema / self.quantum) * self.quantum
            if self.base is None:
                self.base = received
            self.max_drop = max(self.max_drop, self.base - received)
        return max(0.0, self.initial - self.max_drop)
