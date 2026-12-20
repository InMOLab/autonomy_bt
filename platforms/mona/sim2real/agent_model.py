"""
Sim2RealMixin — put in front of the scenario's Agent class by ``agent_class``
when sim2real is active.

With ``firmware_motion`` on, the physical robot lives in a
``FirmwareRobot`` and the agent's ``position`` / ``rotation`` become the
*host's view* of it — exactly as in puppet mode, where they are written by
the WhyCon listener. Everything the BT and the logs see therefore goes
through the same path as on the real robot:

    BT tick → follow()/stop() → G / STOP → FirmwareRobot.step()
            → command_latency → agent.position / rotation

Without ``firmware_motion`` the rotation shim keeps driving the agent; the
mixin then only applies the parameter overrides, the WhyCon idle drift and
idle tracking for the battery model.
"""
import math
import random
from collections import deque

import pygame

from core import utils
from platforms.mona.sim2real import runtime
from platforms.mona.sim2real.battery import make_battery_model
from platforms.mona.sim2real.firmware import FirmwareRobot
from platforms.mona.sim2real.settings import active, is_on, params


def agent_class(base):
    """``base`` itself, or ``base`` with the robot model when sim2real is on."""
    if not active():
        return base
    return type(base.__name__, (Sim2RealMixin, base), {})


def _wrap(a):
    return (a + math.pi) % (2.0 * math.pi) - math.pi


class Sim2RealMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._s2r = RobotModel(self)
        self._battery_model = make_battery_model(self)

    def follow(self, target):
        if self._s2r.robot is not None:
            self._s2r.follow(target)
        else:
            super().follow(target)

    def stop(self):
        super().stop()
        if self._s2r.robot is not None:
            self._s2r.robot.command_stop()

    def update(self):
        if self._s2r.robot is not None:
            # The agent's own velocity stays 0, so super().update() adds no motion.
            self._s2r.update()
            super().update()
        else:
            super().update()
            self._s2r.track_shim_motion()
        if self._battery_model is not None:
            self.battery = self._battery_model.update(runtime.sim_time(), self._s2r.idle_seconds())


class RobotModel:
    def __init__(self, agent):
        self.agent = agent
        self.dt = 1.0 / float(utils.config['simulation']['sampling_freq'])
        self.rng = random.Random(runtime.base_seed() * 7919 + int(agent.agent_id) * 104729 + 17)
        self._t = 0.0

        # physical parameters → agent attributes (used by both controllers)
        if is_on('physical_params'):
            p = params('physical_params')
            spread = float(p['speed_spread'])
            speed = float(p['max_speed'])
            if spread > 0.0:   # robot-to-robot motor / battery differences
                speed = min(1.5 * speed, max(0.5 * speed, self.rng.gauss(speed, spread)))
            agent.max_speed = speed
            agent.max_accel = float(p['max_accel'])
            agent.max_angular_speed = float(p['spin_rate'])

        # firmware motion model (+ drift / IR, which need it)
        self.robot = None
        if is_on('firmware_motion'):
            self.robot = FirmwareRobot(
                agent.position, agent.rotation,
                v_max=agent.max_speed, accel=agent.max_accel, omega=agent.max_angular_speed,
                body_radius=agent.body_radius, fw=params('firmware_motion'), rng=self.rng,
                drift=params('heading_drift') if is_on('heading_drift') else None,
                ir=params('ir_avoidance') if is_on('ir_avoidance') else None,
            )
        self.contact = is_on('body_contact')

        # Host view: latency buffer of (t, x, y, rot)
        self.latency = float(params('command_latency')['latency_s']) if is_on('command_latency') else 0.0
        self._history = deque()
        self._view_pos = pygame.Vector2(agent.position)
        self._view_rot = float(agent.rotation)

        self.idle_drift = float(params('whycon_noise')['idle_drift_px_per_s']) if is_on('whycon_noise') else 0.0

        # Idle tracking for the rotation shim (battery model)
        self._shim_idle_since = 0.0
        self._shim_last_rot = float(agent.rotation)

    # ─── firmware_motion ─────────────────────────────────────────────────

    def follow(self, target):
        """Same computation as MonaClient._compute_motion, from the host view."""
        a = self.agent
        dx = float(target[0]) - a.position.x
        dy = float(target[1]) - a.position.y
        angle = _wrap(math.atan2(dy, dx) - a.rotation)
        self.robot.command_g(math.degrees(angle), math.hypot(dx, dy))

    def update(self):
        """Advance the physical robot and publish the host view."""
        a = self.agent
        r = self.robot
        self._t += self.dt

        # Pose written from outside (GUI drag & drop, per-letter heading reset).
        if (a.position - self._view_pos).length_squared() > 1e-9:
            r.pos = pygame.Vector2(a.position)
            r.v = 0.0
            self._history.clear()
        if abs(a.rotation - self._view_rot) > 1e-12:
            r.rot = float(a.rotation)
            self._history.clear()

        # Puppet parity: MonaAgent.update() sends STOP every tick while no
        # task is assigned (e.g. during GRAPE phase 1 of a new letter).
        if a.assigned_task_id is None:
            r.command_stop()

        others = [o._s2r.robot for o in runtime.agents() if o is not a]
        old = pygame.Vector2(r.pos)
        r.step(self.dt, others)
        if self.contact:
            self._resolve_contacts(others)
        moved = (r.pos - old).length() + r.pushed
        r.pushed = 0.0
        a.distance_moved += moved if moved > 0.0 else self.idle_drift * self.dt

        self._publish_view()

    def _resolve_contacts(self, others):
        """Rigid-disc contact: split every overlap equally between the two robots.

        The other robot's displacement is added to its ``pushed`` counter so
        it shows up in its own distance_moved (WhyCon would see it move).
        """
        r = self.robot
        for o in others:
            d = r.pos - o.pos
            dist = d.length()
            overlap = r.body_radius + o.body_radius - dist
            if overlap <= 0.0:
                continue
            if dist < 1e-9:
                ang = self.rng.uniform(-math.pi, math.pi)
                n = pygame.Vector2(math.cos(ang), math.sin(ang))
            else:
                n = d / dist
            half = 0.5 * overlap
            r.pos += n * half
            o.pos -= n * half
            o.pushed += half

    def _publish_view(self):
        """agent.position / rotation = the robot pose ``latency`` seconds ago."""
        a = self.agent
        r = self.robot
        self._history.append((self._t, r.pos.x, r.pos.y, r.rot))
        while len(self._history) > 1 and self._history[1][0] <= self._t - self.latency:
            self._history.popleft()
        _, a.position.x, a.position.y, a.rotation = self._history[0]
        self._view_pos = pygame.Vector2(a.position)
        self._view_rot = a.rotation

    # ─── rotation shim (firmware_motion off) ─────────────────────────────

    def track_shim_motion(self):
        """WhyCon idle drift + idle tracking."""
        a = self.agent
        self._t += self.dt
        translating = a.velocity.length_squared() > 0.0
        if not translating:
            a.distance_moved += self.idle_drift * self.dt
        if translating or abs(a.rotation - self._shim_last_rot) > 1e-12:
            self._shim_idle_since = self._t + self.dt
        self._shim_last_rot = float(a.rotation)

    def idle_seconds(self):
        """How long the robot has been standing still (firmware IDLE state)."""
        if self.robot is not None:
            return self.robot.idle_seconds()
        return max(0.0, self._t - self._shim_idle_since)
