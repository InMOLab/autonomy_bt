"""
FirmwareRobot — the physical MONA robot running SPACE_MONA_puppet.ino.

A line-by-line port of the firmware's motion and IR-avoidance logic
(scenarios/mona/letter_show/Arduino/SPACE_MONA_puppet.ino):

    handle_udp_packet  → command_g() / command_stop()
    start_motion       → _start_motion()
    control_loop_motion→ step(): TURNING / MOVING
    avoidTask          → _ir_task(): AVOID / ESCAPING / EMERGENCY

Optional physical effects that the firmware does not control:
    heading_drift  — open-loop straight driving curves slightly
    (IR sensing of other robots is geometric, see ``_sense``)

Units: px (= mm), rad, s. Angle sign follows the host (pygame, y down):
positive = clockwise on screen = firmware ``Motors_spin_right``.
"""
import math

import pygame


IDLE = 'IDLE'
TURNING = 'TURNING'
MOVING = 'MOVING'
AVOID = 'AVOID'
ESCAPING = 'ESCAPING'
EMERGENCY = 'EMERGENCY'
_AVOID_STATES = (AVOID, ESCAPING, EMERGENCY)


def _wrap(a):
    return (a + math.pi) % (2.0 * math.pi) - math.pi


class FirmwareRobot:
    def __init__(self, position, rotation, *, v_max, accel, omega, body_radius,
                 fw, rng, drift=None, ir=None):
        # Physical state (ground truth — the host only sees it through
        # the WhyCon view published by RobotModel).
        self.pos = pygame.Vector2(position)
        self.rot = float(rotation)
        self.v = 0.0                       # signed forward speed (px/s)
        self.body_radius = float(body_radius)
        self.pushed = 0.0                  # displacement by other robots since last update (px)

        self.v_max = float(v_max)
        self.accel = float(accel)
        self.omega = float(omega)

        # Firmware constants
        self.deadband = math.radians(float(fw['deadband_deg']))
        self.gate = float(fw['retarget_gate_mm'])
        self.min_cmd = float(fw['min_cmd_mm'])

        # Firmware state
        self.state = IDLE
        self.t = 0.0
        self.idle_since = 0.0
        self.turn_target = 0.0             # |angle| of the current G (rad)
        self.turn_dir = 1
        self.turned = 0.0
        self.move_target = 0.0             # |dist| of the current G (mm)
        self.driven = 0.0

        self.rng = rng

        # Heading drift (per-robot bias drawn once)
        self.drift = drift
        if drift is not None:
            self.drift_bias = math.radians(rng.gauss(0.0, float(drift['bias_std_deg_per_100mm']))) / 100.0
            self.drift_walk = math.radians(float(drift['walk_std_deg_per_sqrt100mm']))
        else:
            self.drift_bias = self.drift_walk = 0.0

        # IR avoidance
        self.ir = ir
        if ir is not None:
            self.ir_angles = [math.radians(a) for a in ir['sensor_angles_deg']]
            self.ir_half_fov = math.radians(float(ir['half_fov_deg']))
        self.spin_cmd = 0                  # AVOID spin direction (+1 right, -1 left)
        self.escaping_until = 0.0
        self.back_until = 0.0
        self.spin_until = 0.0
        self.last_turn_dir = 0
        self.turn_change_count = 0
        self.osc_start = 0.0

    # ─── host → robot (UDP) ─────────────────────────────────────────────

    def command_g(self, angle_deg, dist_mm):
        """``G <angle_deg> <dist_mm>`` — handle_udp_packet()."""
        if dist_mm < self.min_cmd:
            return
        if self.state == MOVING and self.driven < self.gate:
            return
        self._start_motion(angle_deg, dist_mm)

    def command_stop(self):
        """``STOP`` — ignored during avoidance manoeuvres."""
        if self.state in _AVOID_STATES:
            return
        self._clear_motion_targets()
        self.v = 0.0
        self._set_state(IDLE)

    # ─── firmware internals ─────────────────────────────────────────────

    def _start_motion(self, angle_deg, dist_mm):
        if self.state in _AVOID_STATES:
            return
        self.turned = 0.0
        self.driven = 0.0
        angle = math.radians(angle_deg)
        self.turn_target = abs(angle)
        self.turn_dir = 1 if angle > 0 else -1
        self.move_target = abs(dist_mm)
        if self.turn_target > 0 and abs(angle) > self.deadband:
            self.v = 0.0                   # Motors_spin_*: no forward motion while turning
            self._set_state(TURNING)
        elif self.move_target > 0:
            self._set_state(MOVING)
        else:
            self.v = 0.0
            self._set_state(IDLE)

    def _clear_motion_targets(self):
        self.turn_target = self.move_target = 0.0
        self.turned = self.driven = 0.0

    def _set_state(self, state):
        if state == IDLE and self.state != IDLE:
            self.idle_since = self.t
        self.state = state

    def idle_seconds(self):
        return self.t - self.idle_since if self.state == IDLE else 0.0

    # ─── physics + firmware loop ────────────────────────────────────────

    def step(self, dt, others=()):
        self.t += dt
        if self.ir is not None:
            self._ir_task(others)

        state = self.state
        if state == TURNING:
            d = min(self.omega * dt, max(0.0, self.turn_target - self.turned))
            self.rot += self.turn_dir * d
            self.turned += d
            if self.turned >= self.turn_target - 1e-12:
                if self.move_target > 0:
                    self.driven = 0.0
                    self._set_state(MOVING)
                else:
                    self._set_state(IDLE)
        elif state == MOVING:
            self._drive(dt, +1, limit=self.move_target - self.driven)
            if self.driven >= self.move_target - 1e-9:
                self.v = 0.0               # Motors_stop at the encoder target
                self._set_state(IDLE)
        elif state == ESCAPING:
            self._drive(dt, +1)
            if self.t >= self.escaping_until:
                self.v = 0.0
                self._set_state(IDLE)
        elif state == EMERGENCY:
            if self.t < self.back_until:
                self._drive(dt, -1)
            elif self.t < self.spin_until:
                self.v = 0.0
                self.rot -= self.omega * float(self.ir['emergency_spin_ratio']) * dt
            else:
                self.v = 0.0
                self._set_state(IDLE)
        elif state == AVOID:
            self.v = 0.0
            self.rot += self.spin_cmd * self.omega * dt
        else:
            self.v = 0.0
        self.rot = _wrap(self.rot)

    def _drive(self, dt, direction, limit=None):
        target = direction * self.v_max
        dv = target - self.v
        lim = self.accel * dt
        self.v += max(-lim, min(lim, dv))
        ds = self.v * dt
        if limit is not None and abs(ds) > limit:
            ds = math.copysign(max(limit, 0.0), ds)
        self.pos += pygame.Vector2(math.cos(self.rot), math.sin(self.rot)) * ds
        self.driven += abs(ds)
        if self.drift is not None and ds != 0.0:
            s = abs(ds)
            self.rot += self.drift_bias * s + self.rng.gauss(0.0, self.drift_walk * math.sqrt(s / 100.0))

    # ─── IR avoidance (avoidTask) ───────────────────────────────────────

    _IR_RAMP_MM = 20.0   # reading rises from 0 to TH over this distance before range_mm

    def _sense(self, others):
        """Proximity reading per sensor (analog-like).

        Rises linearly as the edge-to-edge gap shrinks: 0 at
        ``range_mm + 20``, TH at ``range_mm``, above TH when closer (so
        ``range_mm: 0`` means "detect on contact").
        """
        p = self.ir
        rng_mm = float(p['range_mm'])
        th = float(p['threshold'])
        vals = [0.0] * 5
        for other in others:
            d = other.pos - self.pos
            dist = d.length()
            edge = dist - self.body_radius - other.body_radius
            if edge >= rng_mm + self._IR_RAMP_MM:
                continue
            bearing = _wrap(math.atan2(d.y, d.x) - self.rot)
            half_width = math.asin(min(1.0, other.body_radius / max(dist, 1e-6)))
            val = th * (1.0 + (rng_mm - edge) / self._IR_RAMP_MM)
            for i, a in enumerate(self.ir_angles):
                if abs(_wrap(bearing - a)) <= self.ir_half_fov + half_width:
                    vals[i] = max(vals[i], val)
        return vals

    def _ir_task(self, others):
        p = self.ir
        th = float(p['threshold'])
        vals = self._sense(others)
        r1, r2, r3, r4, r5 = vals
        obstacle = any(v > th for v in vals)

        # 1st priority: obstacle → AVOID (drops the current G target)
        if obstacle and self.state not in _AVOID_STATES:
            self._clear_motion_targets()
            self.v = 0.0
            self.spin_cmd = 0
            self._set_state(AVOID)

        if self.state == EMERGENCY:
            return

        if self.state == AVOID:
            if all(v <= th for v in vals):
                self.escaping_until = self.t + float(p['escaping_s'])
                self._set_state(ESCAPING)          # Motors_forward(FWD_SPD)
            elif r3 >= th:
                if abs(r2 - r4) <= float(p['delta']) or r2 < r4:
                    self._avoid_spin(-1)
                else:
                    self._avoid_spin(+1)
            elif r1 >= th or r2 >= th:
                self._avoid_spin(+1)
            elif r4 >= th or r5 >= th:
                self._avoid_spin(-1)
            return

        if self.state == ESCAPING and obstacle:
            self._clear_motion_targets()
            self.v = 0.0
            self._set_state(AVOID)

    def _avoid_spin(self, direction):
        self.spin_cmd = direction
        self._check_oscillation(direction)

    def _check_oscillation(self, direction):
        p = self.ir
        if self.last_turn_dir != 0 and direction != self.last_turn_dir:
            if self.t - self.osc_start > float(p['osc_window_s']):
                self.turn_change_count = 1
                self.osc_start = self.t
            else:
                self.turn_change_count += 1
            if self.turn_change_count >= int(p['osc_count']):
                self._start_emergency()
                return
        self.last_turn_dir = direction

    def _start_emergency(self):
        p = self.ir
        self.back_until = self.t + float(p['back_s'])
        self.spin_until = self.back_until + float(p['emergency_spin_s'])
        self.v = 0.0
        self.turn_change_count = 0
        self.last_turn_dir = -1
        self.osc_start = self.t
        self._set_state(EMERGENCY)
