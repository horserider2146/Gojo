"""Power Engine — CATASTROPHIC cursed techniques. Screen-filling devastation."""

import math
import random
import numpy as np

from .gesture_engine import Power, GestureState
from .physics_engine import PhysicsEngine


class PowerEngine:
    def __init__(self, physics: PhysicsEngine):
        self.physics = physics
        self._frame = 0
        self._prev_power = Power.NONE
        self.flash_intensity = 0.0
        self.flash_color = (255, 255, 255)
        self._activation_burst_done = False  # for one-shot activation effects

    def update(self, state: GestureState, dt: float):
        self._frame += 1
        pos = state.position

        # MASSIVE flash on power switch
        if state.power != self._prev_power and state.power != Power.NONE:
            self.flash_intensity = 1.0
            self._activation_burst_done = False
            if state.power == Power.BLUE:
                self.flash_color = (255, 200, 100)
            elif state.power == Power.RED:
                self.flash_color = (50, 50, 255)
            elif state.power == Power.PURPLE:
                self.flash_color = (255, 80, 255)
            elif state.power == Power.INFINITY:
                self.flash_color = (240, 240, 255)
        self._prev_power = state.power

        # Slower flash decay for more dramatic lingering
        self.flash_intensity *= 0.80
        if self.flash_intensity < 0.02:
            self.flash_intensity = 0.0

        # Get all hand positions for multi-hand effects
        positions = state.hand_positions if state.hand_positions else [pos]

        if state.power == Power.INFINITY:
            for p in positions:
                self._infinity(p, state.strength, dt)
            # Two-hand infinity: spawn energy bridge between hands
            if len(positions) >= 2:
                self._infinity_bridge(positions[0], positions[1], dt)
        elif state.power == Power.BLUE:
            for p in positions:
                self._blue(p, state.strength, dt)
            if len(positions) >= 2:
                self._blue_bridge(positions[0], positions[1], dt)
        elif state.power == Power.RED:
            for p in positions:
                self._red(p, state.strength, dt)
            if len(positions) >= 2:
                self._red_bridge(positions[0], positions[1], dt)
        elif state.power == Power.PURPLE:
            self._purple(pos, state.direction, state.strength, dt)

        self._spawn_ambient(state.power, dt)

    # ── Infinity ─────────────────────────────────────────────────────────

    def _infinity(self, center: np.ndarray, strength: float, dt: float):
        self.physics.apply_infinity(center, radius=350)

        # Activation burst — massive particle ring explosion
        if not self._activation_burst_done:
            self._activation_burst_done = True
            for i in range(200):
                angle = 2 * math.pi * i / 200
                r = random.uniform(20, 60)
                pos = center + np.array([math.cos(angle) * r, math.sin(angle) * r])
                vel = np.array([math.cos(angle) * 400, math.sin(angle) * 400])
                self.physics.spawn(
                    pos, vel,
                    lifetime=1.5, max_life=1.5,
                    radius=random.uniform(2, 5),
                    color=(200, 220, 255),
                    kind="energy",
                )

        # Dense multi-ring orbital system
        for ring_r in (50, 90, 130, 180, 240, 310):
            if self._frame % 2 == 0:
                for _ in range(5):
                    angle = random.uniform(0, 2 * math.pi)
                    pos = center + np.array([math.cos(angle) * ring_r, math.sin(angle) * ring_r])
                    tangent = np.array([-math.sin(angle), math.cos(angle)])
                    speed = random.uniform(80, 250)
                    brightness = random.randint(180, 255)
                    self.physics.spawn(
                        pos, tangent * speed,
                        lifetime=2.5,
                        max_life=2.5,
                        radius=random.uniform(2, 5),
                        color=(brightness - 40, brightness - 10, 255),
                        kind="energy",
                    )

        # Sparkle particles — frozen near center, creates dense glowing core
        if self._frame % 2 == 0:
            for _ in range(8):
                angle = random.uniform(0, 2 * math.pi)
                r = random.uniform(5, 50)
                pos = center + np.array([math.cos(angle) * r, math.sin(angle) * r])
                self.physics.spawn(
                    pos, np.zeros(2),
                    lifetime=0.5, max_life=0.5,
                    radius=random.uniform(2, 4),
                    color=(255, 255, 255),
                    kind="spark",
                )

        # Outer distortion particles — large, faint, create sense of warped space
        if self._frame % 3 == 0:
            for _ in range(4):
                angle = random.uniform(0, 2 * math.pi)
                r = random.uniform(200, 400)
                pos = center + np.array([math.cos(angle) * r, math.sin(angle) * r])
                vel = np.array([-math.sin(angle) * 50, math.cos(angle) * 50])
                self.physics.spawn(
                    pos, vel,
                    lifetime=3.0, max_life=3.0,
                    radius=random.uniform(6, 12),
                    color=(100, 120, 180),
                    kind="distortion",
                )

    # ── Blue (Attraction) ───────────────────────────────────────────────

    def _blue(self, center: np.ndarray, strength: float, dt: float):
        self.physics.apply_attraction(center, strength, radius=700)

        # Activation burst — implosion
        if not self._activation_burst_done:
            self._activation_burst_done = True
            for i in range(150):
                angle = 2 * math.pi * i / 150
                r = random.uniform(300, 600)
                pos = center + np.array([math.cos(angle) * r, math.sin(angle) * r])
                vel = (center - pos) * random.uniform(1.5, 3.0)
                self.physics.spawn(
                    pos, vel,
                    lifetime=1.5, max_life=1.5,
                    radius=random.uniform(3, 7),
                    color=(80, 150, 255),
                    kind="energy",
                )

        # MASSIVE inward spiral storm — 3x more particles
        for _ in range(18):
            angle = random.uniform(0, 2 * math.pi)
            r = random.uniform(80, 600)
            pos = center + np.array([math.cos(angle) * r, math.sin(angle) * r])
            toward = (center - pos)
            norm = np.linalg.norm(toward)
            if norm > 1:
                toward = toward / norm
            vel = toward * random.uniform(200, 600)
            # Add tangential for spiral
            perp = np.array([-toward[1], toward[0]])
            vel += perp * random.uniform(100, 300)
            self.physics.spawn(
                pos, vel,
                lifetime=2.0,
                max_life=2.0,
                radius=random.uniform(2, 8),
                color=(random.randint(40, 120), random.randint(100, 200), 255),
                kind="energy",
            )

        # Dense inner vortex core
        if self._frame % 2 == 0:
            for _ in range(10):
                angle = random.uniform(0, 2 * math.pi)
                r = random.uniform(10, 70)
                pos = center + np.array([math.cos(angle) * r, math.sin(angle) * r])
                tangent = np.array([-math.sin(angle), math.cos(angle)])
                self.physics.spawn(
                    pos, tangent * random.uniform(200, 400),
                    lifetime=0.6, max_life=0.6,
                    radius=random.uniform(3, 7),
                    color=(120, 200, 255),
                    kind="energy",
                )

        # Lightning streaks converging on center
        if self._frame % 2 == 0:
            for _ in range(6):
                angle = random.uniform(0, 2 * math.pi)
                r = random.uniform(200, 500)
                pos = center + np.array([math.cos(angle) * r, math.sin(angle) * r])
                vel = (center - pos) * 5.0
                self.physics.spawn(
                    pos, vel,
                    lifetime=0.2, max_life=0.2,
                    radius=random.uniform(1, 3),
                    color=(220, 240, 255),
                    kind="lightning",
                )

        # Debris being ripped inward
        if self._frame % 3 == 0:
            for _ in range(5):
                edge = random.choice(["top", "bottom", "left", "right"])
                if edge == "top":
                    pos = np.array([random.uniform(0, self.physics.w), 0.0])
                elif edge == "bottom":
                    pos = np.array([random.uniform(0, self.physics.w), float(self.physics.h)])
                elif edge == "left":
                    pos = np.array([0.0, random.uniform(0, self.physics.h)])
                else:
                    pos = np.array([float(self.physics.w), random.uniform(0, self.physics.h)])
                vel = (center - pos) * random.uniform(0.8, 2.0)
                self.physics.spawn(
                    pos, vel,
                    lifetime=2.5, max_life=2.5,
                    radius=random.uniform(2, 5),
                    color=(60, 100, 200),
                    kind="debris",
                )

    # ── Red (Repulsion) ─────────────────────────────────────────────────

    def _red(self, center: np.ndarray, strength: float, dt: float):
        self.physics.apply_repulsion(center, strength, radius=900)

        # Activation burst — NUCLEAR EXPLOSION
        if not self._activation_burst_done:
            self._activation_burst_done = True
            for i in range(300):
                angle = random.uniform(0, 2 * math.pi)
                speed = random.uniform(800, 2500)
                vel = np.array([math.cos(angle) * speed, math.sin(angle) * speed])
                self.physics.spawn(
                    center.copy(), vel,
                    lifetime=random.uniform(0.8, 2.0),
                    max_life=2.0,
                    radius=random.uniform(3, 10),
                    color=(255, random.randint(30, 120), random.randint(10, 60)),
                    kind="energy",
                )
            # Initial shockwave rings
            for ring in range(3):
                ring_r = 20 + ring * 30
                for i in range(40):
                    angle = 2 * math.pi * i / 40
                    pos = center + np.array([math.cos(angle) * ring_r, math.sin(angle) * ring_r])
                    vel = np.array([math.cos(angle) * (600 + ring * 200), math.sin(angle) * (600 + ring * 200)])
                    self.physics.spawn(
                        pos, vel,
                        lifetime=1.0, max_life=1.0,
                        radius=5,
                        color=(255, 150, 80),
                        kind="shockwave",
                    )

        # Continuous explosion burst — RELENTLESS
        for _ in range(20):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(500, 1800)
            vel = np.array([math.cos(angle) * speed, math.sin(angle) * speed])
            self.physics.spawn(
                center.copy(), vel,
                lifetime=random.uniform(0.4, 1.5),
                max_life=1.5,
                radius=random.uniform(3, 9),
                color=(
                    255,
                    random.randint(20, 130),
                    random.randint(5, 50),
                ),
                kind="energy",
            )

        # Hot white-yellow sparks — MANY more
        for _ in range(10):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(800, 2200)
            vel = np.array([math.cos(angle) * speed, math.sin(angle) * speed])
            self.physics.spawn(
                center.copy(), vel,
                lifetime=0.35, max_life=0.35,
                radius=random.uniform(1, 3),
                color=(255, 255, random.randint(150, 255)),
                kind="spark",
            )

        # Continuous shockwave rings
        if self._frame % 3 == 0:
            ring_r = random.uniform(30, 80)
            for i in range(30):
                angle = 2 * math.pi * i / 30
                pos = center + np.array([math.cos(angle) * ring_r, math.sin(angle) * ring_r])
                vel = np.array([math.cos(angle) * 500, math.sin(angle) * 500])
                self.physics.spawn(
                    pos, vel,
                    lifetime=0.7, max_life=0.7,
                    radius=4,
                    color=(255, 120, 50),
                    kind="shockwave",
                )

        # Fire debris chunks
        if self._frame % 2 == 0:
            for _ in range(6):
                angle = random.uniform(0, 2 * math.pi)
                r = random.uniform(30, 150)
                pos = center + np.array([math.cos(angle) * r, math.sin(angle) * r])
                vel = np.array([math.cos(angle) * random.uniform(200, 600),
                               math.sin(angle) * random.uniform(200, 600)])
                self.physics.spawn(
                    pos, vel,
                    lifetime=1.5, max_life=1.5,
                    radius=random.uniform(4, 8),
                    color=(255, random.randint(60, 180), 0),
                    kind="debris",
                )

    # ── Purple (Hollow Purple beam) ─────────────────────────────────────

    def _purple(self, origin: np.ndarray, direction: np.ndarray, strength: float, dt: float):
        self.physics.apply_beam_delete(origin, direction, width=120)
        d = direction
        norm = np.linalg.norm(d)
        if norm < 0.01:
            d = np.array([1.0, 0.0])
        else:
            d = d / norm
        perp = np.array([-d[1], d[0]])

        # Activation burst — reality tear
        if not self._activation_burst_done:
            self._activation_burst_done = True
            for i in range(200):
                angle = random.uniform(0, 2 * math.pi)
                speed = random.uniform(300, 1000)
                pos = origin + d * random.uniform(0, 200)
                vel = np.array([math.cos(angle) * speed, math.sin(angle) * speed])
                self.physics.spawn(
                    pos, vel,
                    lifetime=1.0, max_life=1.0,
                    radius=random.uniform(2, 6),
                    color=(random.randint(150, 255), random.randint(50, 150), 255),
                    kind="energy",
                )

        # DENSE beam core — massive particle stream
        for _ in range(35):
            dist_along = random.uniform(5, 1200)
            spread = random.gauss(0, 30)
            pos = origin + d * dist_along + perp * spread
            vel = d * random.uniform(400, 1000) + perp * random.gauss(0, 80)
            self.physics.spawn(
                pos, vel,
                lifetime=0.4,
                max_life=0.4,
                radius=random.uniform(2, 7),
                color=(random.randint(160, 240), random.randint(30, 140), 255),
                kind="beam",
            )

        # Beam edge disintegration — violent debris
        for _ in range(12):
            dist_along = random.uniform(20, 1000)
            side = random.choice([-1, 1])
            pos = origin + d * dist_along + perp * side * random.uniform(60, 180)
            vel = perp * side * random.uniform(200, 700) + d * random.uniform(50, 300)
            # Add chaotic spin
            vel += np.array([random.gauss(0, 200), random.gauss(0, 200)])
            self.physics.spawn(
                pos, vel,
                lifetime=0.8, max_life=0.8,
                radius=random.uniform(2, 5),
                color=(200, 150, 255),
                kind="debris",
            )

        # Origin energy sphere — DENSE glowing mass
        for _ in range(12):
            angle = random.uniform(0, 2 * math.pi)
            r = random.uniform(3, 55)
            pos = origin + np.array([math.cos(angle) * r, math.sin(angle) * r])
            vel = np.array([math.cos(angle) * 30, math.sin(angle) * 30])
            self.physics.spawn(
                pos, vel,
                lifetime=0.25, max_life=0.25,
                radius=random.uniform(3, 8),
                color=(255, 200, 255),
                kind="energy",
            )

        # Reality distortion — large faint particles around the beam
        if self._frame % 2 == 0:
            for _ in range(6):
                dist_along = random.uniform(50, 800)
                side = random.choice([-1, 1])
                pos = origin + d * dist_along + perp * side * random.uniform(120, 300)
                vel = perp * side * random.uniform(50, 150)
                self.physics.spawn(
                    pos, vel,
                    lifetime=1.2, max_life=1.2,
                    radius=random.uniform(8, 15),
                    color=(120, 60, 160),
                    kind="distortion",
                )

        # Sparking lightning along beam edges
        if self._frame % 2 == 0:
            for _ in range(8):
                dist_along = random.uniform(10, 900)
                side = random.choice([-1, 1])
                pos = origin + d * dist_along + perp * side * random.uniform(40, 100)
                vel = perp * side * random.uniform(500, 1200)
                self.physics.spawn(
                    pos, vel,
                    lifetime=0.12, max_life=0.12,
                    radius=random.uniform(1, 2),
                    color=(240, 220, 255),
                    kind="lightning",
                )

    # ── Two-Hand Bridge Effects ────────────────────────────────────────

    def _infinity_bridge(self, pos1: np.ndarray, pos2: np.ndarray, dt: float):
        """Energy arc connecting two Infinity hands — looks like domain barrier."""
        d = pos2 - pos1
        dist = np.linalg.norm(d)
        if dist < 10:
            return
        d_norm = d / dist
        perp = np.array([-d_norm[1], d_norm[0]])

        # Arc of energy particles between hands
        for _ in range(12):
            t = random.uniform(0.05, 0.95)
            point = pos1 + d * t
            # Sine wave offset for arc shape
            wave = math.sin(t * math.pi) * dist * 0.3
            offset = perp * wave * random.uniform(0.8, 1.2)
            pos = point + offset + np.array([random.gauss(0, 5), random.gauss(0, 5)])
            vel = perp * random.gauss(0, 50)
            self.physics.spawn(
                pos, vel,
                lifetime=0.5, max_life=0.5,
                radius=random.uniform(2, 5),
                color=(200, 220, 255),
                kind="energy",
            )

        # Sparks jumping between hands
        if self._frame % 3 == 0:
            for _ in range(4):
                t = random.uniform(0, 1)
                pos = pos1 + d * t + perp * random.gauss(0, 15)
                vel = d_norm * random.uniform(-200, 200) + perp * random.gauss(0, 100)
                self.physics.spawn(
                    pos, vel,
                    lifetime=0.2, max_life=0.2,
                    radius=random.uniform(1, 2),
                    color=(255, 255, 255),
                    kind="lightning",
                )

    def _blue_bridge(self, pos1: np.ndarray, pos2: np.ndarray, dt: float):
        """Gravitational corridor between two Blue hands — matter compression."""
        d = pos2 - pos1
        dist = np.linalg.norm(d)
        if dist < 10:
            return
        d_norm = d / dist
        perp = np.array([-d_norm[1], d_norm[0]])
        center = (pos1 + pos2) / 2

        # Vortex corridor — particles spiral along the line
        for _ in range(10):
            t = random.uniform(0, 1)
            angle = self._frame * 0.3 + t * 8
            spiral_r = 30 + 20 * math.sin(t * math.pi)
            point = pos1 + d * t
            offset = np.array([math.cos(angle), math.sin(angle)]) * spiral_r
            pos = point + offset
            vel = d_norm * random.uniform(100, 300) * (1 if random.random() > 0.5 else -1)
            self.physics.spawn(
                pos, vel,
                lifetime=0.6, max_life=0.6,
                radius=random.uniform(2, 5),
                color=(80, 160, 255),
                kind="energy",
            )

        # Compression zone at midpoint — dense core
        for _ in range(6):
            angle = random.uniform(0, 2 * math.pi)
            r = random.uniform(5, 30)
            pos = center + np.array([math.cos(angle) * r, math.sin(angle) * r])
            self.physics.spawn(
                pos, np.zeros(2),
                lifetime=0.3, max_life=0.3,
                radius=random.uniform(3, 6),
                color=(150, 210, 255),
                kind="energy",
            )

    def _red_bridge(self, pos1: np.ndarray, pos2: np.ndarray, dt: float):
        """Explosive wall between two Red fists — devastation corridor."""
        d = pos2 - pos1
        dist = np.linalg.norm(d)
        if dist < 10:
            return
        d_norm = d / dist
        perp = np.array([-d_norm[1], d_norm[0]])

        # Explosive particles erupting along the line
        for _ in range(15):
            t = random.uniform(0, 1)
            point = pos1 + d * t
            # Explode perpendicular to the bridge
            side = random.choice([-1, 1])
            vel = perp * side * random.uniform(300, 800) + d_norm * random.gauss(0, 100)
            self.physics.spawn(
                point + perp * side * random.uniform(0, 20), vel,
                lifetime=0.6, max_life=0.6,
                radius=random.uniform(3, 7),
                color=(255, random.randint(40, 120), random.randint(10, 40)),
                kind="energy",
            )

        # Shockwave expanding from the bridge line
        if self._frame % 4 == 0:
            for i in range(20):
                t = i / 20.0
                point = pos1 + d * t
                side = random.choice([-1, 1])
                vel = perp * side * 400
                self.physics.spawn(
                    point.copy(), vel,
                    lifetime=0.5, max_life=0.5,
                    radius=3,
                    color=(255, 150, 60),
                    kind="shockwave",
                )

    # ── Ambient particles ───────────────────────────────────────────────

    def _spawn_ambient(self, power: Power, dt: float):
        w, h = self.physics.w, self.physics.h

        # Power-specific ambient
        if power == Power.BLUE and self._frame % 2 == 0:
            # Dust being pulled inward from everywhere
            for _ in range(4):
                pos = np.array([random.uniform(0, w), random.uniform(0, h)])
                vel = np.array([random.gauss(0, 20), random.gauss(0, 20)])
                self.physics.spawn(
                    pos, vel,
                    lifetime=4.0, max_life=4.0,
                    radius=random.uniform(1, 3),
                    color=(80, 120, 200),
                    kind="debris",
                )
        elif power == Power.RED and self._frame % 2 == 0:
            # Embers and ash floating
            for _ in range(3):
                pos = np.array([random.uniform(0, w), random.uniform(0, h)])
                vel = np.array([random.gauss(0, 40), random.uniform(-60, -20)])
                self.physics.spawn(
                    pos, vel,
                    lifetime=3.0, max_life=3.0,
                    radius=random.uniform(1, 3),
                    color=(255, random.randint(80, 160), 0),
                    kind="spark",
                )
        elif power == Power.PURPLE and self._frame % 3 == 0:
            # Space distortion ambient
            for _ in range(3):
                pos = np.array([random.uniform(0, w), random.uniform(0, h)])
                vel = np.array([random.gauss(0, 15), random.gauss(0, 15)])
                self.physics.spawn(
                    pos, vel,
                    lifetime=3.0, max_life=3.0,
                    radius=random.uniform(3, 8),
                    color=(100, 60, 140),
                    kind="distortion",
                )
        else:
            # Default ambient — sparse
            if self._frame % 5 != 0:
                return
            for _ in range(3):
                pos = np.array([random.uniform(0, w), random.uniform(0, h)])
                vel = np.array([random.gauss(0, 20), random.gauss(0, 20)])
                self.physics.spawn(
                    pos, vel,
                    lifetime=4.0, max_life=4.0,
                    radius=random.uniform(1.5, 3),
                    color=(120, 120, 150),
                    kind="debris",
                )
