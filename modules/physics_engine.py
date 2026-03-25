"""Physics Engine — CATASTROPHIC force simulation. Everything is turned to 11."""

import numpy as np
from dataclasses import dataclass, field


@dataclass
class Particle:
    pos: np.ndarray          # [x, y]
    vel: np.ndarray          # [x, y]
    acc: np.ndarray = field(default_factory=lambda: np.zeros(2))
    lifetime: float = 2.0    # seconds remaining
    max_life: float = 2.0
    radius: float = 3.0
    color: tuple = (255, 255, 255)
    kind: str = "default"    # "default", "energy", "debris", "beam", "shockwave", "spark", "lightning", "ring", "distortion"

    @property
    def alive(self) -> bool:
        return self.lifetime > 0

    @property
    def alpha(self) -> float:
        return max(0.0, self.lifetime / self.max_life)


class PhysicsEngine:
    MAX_PARTICLES = 6000  # MASSIVE increase for catastrophic density

    def __init__(self, width=1280, height=720):
        self.w = width
        self.h = height
        self.particles: list[Particle] = []
        self.screen_shake: float = 0.0
        self.chromatic_offset: float = 0.0  # for chromatic aberration
        self.time_slow: float = 1.0  # time dilation factor

    def spawn(self, pos, vel=None, **kwargs) -> Particle:
        if len(self.particles) >= self.MAX_PARTICLES:
            return None
        vel = vel if vel is not None else np.zeros(2)
        p = Particle(pos=np.array(pos, dtype=float), vel=np.array(vel, dtype=float), **kwargs)
        self.particles.append(p)
        return p

    def apply_attraction(self, center: np.ndarray, strength: float, radius: float = 700):
        """Blue — DEVASTATING gravitational singularity. Warps everything."""
        for p in self.particles:
            d = center - p.pos
            dist = np.linalg.norm(d)
            if 0 < dist < radius:
                # Inverse square law — gets INSANE near center
                force = strength / (dist * dist + 15)
                p.acc += d / dist * force * 5000
                # Massive tangential spin — creates tornado effect
                perp = np.array([-d[1], d[0]])
                spin_force = force * 1500 * (1.0 - dist / radius)
                p.acc += perp / dist * spin_force
                # Near-center particles get sucked in violently
                if dist < 80:
                    p.acc += d / dist * force * 8000
                    p.vel *= 0.92  # dampen to create dense core
        self.screen_shake = max(self.screen_shake, strength * 8)
        self.chromatic_offset = max(self.chromatic_offset, strength * 4)

    def apply_repulsion(self, center: np.ndarray, strength: float, radius: float = 900):
        """Red — APOCALYPTIC explosion. Screen-shaking devastation."""
        for p in self.particles:
            d = p.pos - center
            dist = np.linalg.norm(d)
            if 0 < dist < radius:
                # Exponential falloff — massive near center, still strong far away
                force = strength / (dist + 5) * 1.5
                p.acc += d / dist * force * 6000
                # Add random turbulence for chaotic feel
                turbulence = np.array([
                    np.random.normal(0, force * 300),
                    np.random.normal(0, force * 300)
                ])
                p.acc += turbulence
                # Inner blast zone — EXTREME force
                if dist < 100:
                    p.acc += d / dist * force * 12000
        self.screen_shake = max(self.screen_shake, strength * 30)
        self.chromatic_offset = max(self.chromatic_offset, strength * 8)

    def apply_infinity(self, center: np.ndarray, radius: float = 350):
        """Infinity — reality-bending distortion field."""
        for p in self.particles:
            d = p.pos - center
            dist = np.linalg.norm(d)
            if dist < radius:
                factor = (dist / radius) ** 3  # cubic — MUCH stronger near center
                p.vel *= 0.4 + 0.6 * factor
                # Strong orbital push
                if dist > 3:
                    perp = np.array([-d[1], d[0]]) / dist
                    orbital_speed = 300 * (1.0 - factor)
                    p.acc += perp * orbital_speed
                    # Gentle inward pull to keep particles trapped
                    p.acc -= d / dist * 80 * (1.0 - factor)
        self.chromatic_offset = max(self.chromatic_offset, 2.0)

    def apply_beam_delete(self, origin: np.ndarray, direction: np.ndarray, width: float = 120):
        """Purple — WIDE annihilation corridor. Erases reality."""
        if np.linalg.norm(direction) < 0.01:
            return
        d = direction / np.linalg.norm(direction)
        perp = np.array([-d[1], d[0]])
        surviving = []
        for p in self.particles:
            offset = p.pos - origin
            along = np.dot(offset, d)
            across = abs(np.dot(offset, perp))
            if along > 0 and across < width:
                continue  # annihilated
            # Particles near the beam get violently pushed away
            if along > 0 and across < width * 2.5:
                push_dir = perp * (1 if np.dot(offset, perp) > 0 else -1)
                push_force = 3000 * (1.0 - across / (width * 2.5))
                p.acc += push_dir * push_force
                p.acc += np.array([np.random.normal(0, 500), np.random.normal(0, 500)])
            surviving.append(p)
        self.particles = surviving
        self.screen_shake = max(self.screen_shake, 35)
        self.chromatic_offset = max(self.chromatic_offset, 12)

    def update(self, dt: float):
        alive = []
        effective_dt = dt * self.time_slow
        for p in self.particles:
            p.vel += p.acc * effective_dt
            # Speed limit to prevent insanity
            speed = np.linalg.norm(p.vel)
            if speed > 3000:
                p.vel = p.vel / speed * 3000
            p.vel *= 0.97
            p.pos += p.vel * effective_dt
            p.acc = np.zeros(2)
            p.lifetime -= dt

            # Soft boundary — particles fade at edges instead of hard bounce
            margin = 50
            if p.pos[0] < -margin or p.pos[0] > self.w + margin:
                p.vel[0] *= -0.3
                p.pos[0] = np.clip(p.pos[0], -margin, self.w + margin)
            if p.pos[1] < -margin or p.pos[1] > self.h + margin:
                p.vel[1] *= -0.3
                p.pos[1] = np.clip(p.pos[1], -margin, self.h + margin)

            if p.alive:
                alive.append(p)
        self.particles = alive

        # Decay screen shake
        self.screen_shake *= 0.82
        if self.screen_shake < 0.5:
            self.screen_shake = 0.0

        # Decay chromatic aberration
        self.chromatic_offset *= 0.88
        if self.chromatic_offset < 0.3:
            self.chromatic_offset = 0.0

    def clear(self):
        self.particles.clear()
