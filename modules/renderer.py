"""Visual Rendering Engine — CATASTROPHIC. Screen-filling devastation like SAT0RU."""

import math
import random
import cv2
import numpy as np

from .gesture_engine import Power, GestureState
from .physics_engine import PhysicsEngine, Particle


class Renderer:
    def __init__(self, width=1280, height=720):
        self.w = width
        self.h = height
        self._trail_layer = np.zeros((height, width, 3), dtype=np.uint8)
        self._glow_layer = np.zeros((height, width, 3), dtype=np.uint8)
        self._heavy_glow = np.zeros((height, width, 3), dtype=np.uint8)
        self._frame = 0
        # Pre-compute vignette mask
        X = cv2.getGaussianKernel(width, width * 0.45)
        Y = cv2.getGaussianKernel(height, height * 0.45)
        self._vignette_mask = (Y @ X.T)
        self._vignette_mask = self._vignette_mask / self._vignette_mask.max()
        self._vignette_mask = self._vignette_mask ** 0.6

    def render(self, frame: np.ndarray, state: GestureState, physics: PhysicsEngine,
               flash_intensity: float = 0.0, flash_color: tuple = (255, 255, 255)) -> np.ndarray:
        self._frame += 1
        canvas = frame.copy()

        # HEAVY darkening for dramatic contrast — scene is mostly black
        canvas = cv2.addWeighted(canvas, 0.30, np.zeros_like(canvas), 0.70, 0)

        # Power-based color tint — stronger
        if state.power == Power.BLUE:
            tint = np.full_like(canvas, (100, 50, 0), dtype=np.uint8)
            canvas = cv2.addWeighted(canvas, 0.82, tint, 0.18, 0)
        elif state.power == Power.RED:
            tint = np.full_like(canvas, (0, 0, 80), dtype=np.uint8)
            canvas = cv2.addWeighted(canvas, 0.78, tint, 0.22, 0)
        elif state.power == Power.PURPLE:
            tint = np.full_like(canvas, (60, 0, 60), dtype=np.uint8)
            canvas = cv2.addWeighted(canvas, 0.75, tint, 0.25, 0)
        elif state.power == Power.INFINITY:
            tint = np.full_like(canvas, (50, 40, 20), dtype=np.uint8)
            canvas = cv2.addWeighted(canvas, 0.85, tint, 0.15, 0)

        # Fade trail layers — slower fade = longer, more dramatic trails
        self._trail_layer = (self._trail_layer * 0.94).astype(np.uint8)
        self._glow_layer = (self._glow_layer * 0.85).astype(np.uint8)
        self._heavy_glow = (self._heavy_glow * 0.75).astype(np.uint8)

        # Draw particles across all layers
        self._draw_particles(physics.particles)

        # Multi-pass blur for MASSIVE glow
        glow_small = cv2.GaussianBlur(self._glow_layer, (31, 31), 0)
        glow_big = cv2.GaussianBlur(self._heavy_glow, (71, 71), 0)

        # Composite: canvas + trails + glow (multi-layer)
        canvas_f = canvas.astype(np.float32)
        trail_f = self._trail_layer.astype(np.float32)
        glow_small_f = glow_small.astype(np.float32)
        glow_big_f = glow_big.astype(np.float32)

        combined = canvas_f + trail_f * 1.0 + glow_small_f * 0.9 + glow_big_f * 0.6
        canvas = np.clip(combined, 0, 255).astype(np.uint8)

        # Power-specific field effects — MASSIVE — draw for ALL hands
        if state.power != Power.NONE and state.confidence > 0.3:
            # Collect all valid hand positions
            all_positions = []
            for hp in (state.hand_positions if state.hand_positions else [state.position]):
                try:
                    pt = tuple(np.array(hp).astype(int))
                    all_positions.append(pt)
                except Exception:
                    pass
            if not all_positions:
                all_positions = [tuple(state.position.astype(int))]

            if state.power == Power.INFINITY:
                for pos in all_positions:
                    self._draw_infinity_field(canvas, pos)
                if len(all_positions) >= 2:
                    self._draw_bridge_arc(canvas, all_positions[0], all_positions[1],
                                          (200, 220, 255))
            elif state.power == Power.BLUE:
                for pos in all_positions:
                    self._draw_blue_vortex(canvas, pos, state.strength)
                if len(all_positions) >= 2:
                    self._draw_bridge_arc(canvas, all_positions[0], all_positions[1],
                                          (255, 200, 120))
            elif state.power == Power.RED:
                for pos in all_positions:
                    self._draw_red_shockwave(canvas, pos, state.strength)
                if len(all_positions) >= 2:
                    self._draw_bridge_arc(canvas, all_positions[0], all_positions[1],
                                          (60, 80, 255))
            elif state.power == Power.PURPLE:
                self._draw_purple_beam(canvas, all_positions[0], state.direction)

        # Chromatic aberration
        if physics.chromatic_offset > 0.5:
            canvas = self._apply_chromatic_aberration(canvas, int(physics.chromatic_offset))

        # Screen flash — brighter, more dramatic
        if flash_intensity > 0.03:
            flash_overlay = np.full_like(canvas, flash_color, dtype=np.uint8)
            alpha = min(flash_intensity * 0.75, 0.75)
            canvas = cv2.addWeighted(canvas, 1.0 - alpha, flash_overlay, alpha, 0)

        # Screen shake
        shake = physics.screen_shake
        if shake > 1:
            dx = int(random.gauss(0, shake * 1.5))
            dy = int(random.gauss(0, shake * 1.5))
            M = np.float32([[1, 0, dx], [0, 1, dy]])
            canvas = cv2.warpAffine(canvas, M, (self.w, self.h), borderMode=cv2.BORDER_REFLECT)

        # Vignette
        canvas = self._apply_vignette(canvas)

        return canvas

    # ── Particles ────────────────────────────────────────────────────────

    def _draw_particles(self, particles: list[Particle]):
        for p in particles:
            a = p.alpha
            x, y = int(p.pos[0]), int(p.pos[1])
            if not (-20 <= x < self.w + 20 and -20 <= y < self.h + 20):
                continue
            r = max(1, int(p.radius * (0.3 + 0.7 * a)))
            color = tuple(int(c * a) for c in p.color)

            # Core particle on trail layer
            cv2.circle(self._trail_layer, (x, y), r, color, -1)

            # Glow halo — bigger and brighter
            if p.kind in ("energy", "beam", "spark", "lightning"):
                glow_r = r * 4
                glow_color = tuple(min(255, int(c * a * 0.6)) for c in p.color)
                cv2.circle(self._glow_layer, (x, y), glow_r, glow_color, -1)
                # Extra heavy glow for energy and beam
                if p.kind in ("energy", "beam"):
                    heavy_r = r * 7
                    heavy_color = tuple(min(255, int(c * a * 0.3)) for c in p.color)
                    cv2.circle(self._heavy_glow, (x, y), heavy_r, heavy_color, -1)

            # Lightning gets a bright white core + streak
            if p.kind == "lightning":
                cv2.circle(self._trail_layer, (x, y), max(1, r), (255, 255, 255), -1)
                # Draw a short line in velocity direction
                speed = np.linalg.norm(p.vel)
                if speed > 10:
                    d = p.vel / speed
                    end = (int(x + d[0] * r * 6), int(y + d[1] * r * 6))
                    cv2.line(self._trail_layer, (x, y), end, (220, 230, 255), max(1, r // 2), cv2.LINE_AA)

            # Extra bright core for sparks
            if p.kind == "spark":
                cv2.circle(self._trail_layer, (x, y), max(1, r // 2), (255, 255, 255), -1)

            # Shockwave — massive glow ring
            if p.kind == "shockwave":
                cv2.circle(self._glow_layer, (x, y), r * 5, tuple(min(255, c) for c in color), -1)
                cv2.circle(self._heavy_glow, (x, y), r * 8, tuple(c // 3 for c in color), -1)

            # Distortion — large, very faint
            if p.kind == "distortion":
                dist_r = r * 3
                dist_color = tuple(min(255, int(c * a * 0.4)) for c in p.color)
                cv2.circle(self._glow_layer, (x, y), dist_r, dist_color, -1)

    # ── Infinity: reality-bending distortion field ─────────────────────

    def _draw_infinity_field(self, canvas, center):
        overlay = canvas.copy()
        pulse = 0.8 + 0.2 * math.sin(self._frame * 0.12)
        pulse2 = 0.7 + 0.3 * math.sin(self._frame * 0.08 + 1.0)

        # Many concentric rings — pulsing and breathing
        for i in range(10):
            r = int((40 + i * 35) * pulse)
            thickness = max(1, 4 - i // 3)
            brightness = int(180 + 50 * math.sin(self._frame * 0.1 + i * 0.7))
            color = (brightness - 20, brightness, 255)
            cv2.circle(overlay, center, r, color, thickness, cv2.LINE_AA)

        cv2.addWeighted(overlay, 0.5, canvas, 0.5, 0, canvas)

        # Rotating arc system — multiple layers
        arc_overlay = canvas.copy()
        for layer in range(3):
            for j in range(4):
                angle = self._frame * (0.06 + layer * 0.02) + j * (math.pi / 2) + layer * 0.5
                start_angle = int(math.degrees(angle)) % 360
                arc_r = int((120 + layer * 80) * pulse2)
                thickness = max(1, 3 - layer)
                brightness = int(200 - layer * 40)
                cv2.ellipse(arc_overlay, center, (arc_r, arc_r), 0,
                           start_angle, start_angle + 50 - layer * 10,
                           (brightness, brightness + 20, 255), thickness, cv2.LINE_AA)
        cv2.addWeighted(arc_overlay, 0.4, canvas, 0.6, 0, canvas)

        # Inner core glow — multi-layer
        glow_overlay = canvas.copy()
        cv2.circle(glow_overlay, center, 60, (160, 180, 255), -1, cv2.LINE_AA)
        cv2.circle(glow_overlay, center, 40, (190, 210, 255), -1, cv2.LINE_AA)
        cv2.circle(glow_overlay, center, 22, (220, 235, 255), -1, cv2.LINE_AA)
        cv2.circle(glow_overlay, center, 10, (245, 250, 255), -1, cv2.LINE_AA)
        cv2.addWeighted(glow_overlay, 0.3, canvas, 0.7, 0, canvas)

        # Hex pattern / geometric shapes (like domain barriers)
        hex_overlay = canvas.copy()
        for i in range(6):
            angle1 = self._frame * 0.04 + i * (math.pi / 3)
            angle2 = angle1 + math.pi / 3
            r = int(200 * pulse2)
            pt1 = (int(center[0] + math.cos(angle1) * r), int(center[1] + math.sin(angle1) * r))
            pt2 = (int(center[0] + math.cos(angle2) * r), int(center[1] + math.sin(angle2) * r))
            cv2.line(hex_overlay, pt1, pt2, (180, 200, 255), 1, cv2.LINE_AA)
        cv2.addWeighted(hex_overlay, 0.3, canvas, 0.7, 0, canvas)

    # ── Blue: devastating gravitational vortex ─────────────────────────

    def _draw_blue_vortex(self, canvas, center, strength):
        overlay = canvas.copy()

        # MASSIVE spinning spiral arms — more arms, longer
        for arm in range(6):
            pts = []
            base_angle = self._frame * 0.15 + arm * (math.pi / 3)
            for step in range(50):
                t = step / 50.0
                r = 15 + t * 450 * strength
                angle = base_angle + t * 5.0
                x = int(center[0] + math.cos(angle) * r)
                y = int(center[1] + math.sin(angle) * r)
                pts.append([x, y])
            if len(pts) > 1:
                pts_arr = np.array(pts, dtype=np.int32)
                # Thicker arms with glow
                cv2.polylines(overlay, [pts_arr], False, (80, 140, 255), 3, cv2.LINE_AA)
                cv2.polylines(overlay, [pts_arr], False, (140, 200, 255), 1, cv2.LINE_AA)

        # Dense ring system
        for i in range(12):
            pulse = math.sin(self._frame * 0.25 + i * 0.4)
            r = int((20 + i * 35) * (0.85 + 0.15 * pulse) * strength)
            if r > 5:
                bright = int(130 + 60 * pulse)
                cv2.circle(overlay, center, r, (bright // 3, bright, 255), 2, cv2.LINE_AA)

        cv2.addWeighted(overlay, 0.55, canvas, 0.45, 0, canvas)

        # MASSIVE core — multi-layer
        core_overlay = canvas.copy()
        cv2.circle(core_overlay, center, 50, (60, 120, 255), -1, cv2.LINE_AA)
        cv2.circle(core_overlay, center, 35, (90, 160, 255), -1, cv2.LINE_AA)
        cv2.circle(core_overlay, center, 22, (140, 200, 255), -1, cv2.LINE_AA)
        cv2.circle(core_overlay, center, 12, (200, 230, 255), -1, cv2.LINE_AA)
        cv2.circle(core_overlay, center, 5, (240, 250, 255), -1, cv2.LINE_AA)
        cv2.addWeighted(core_overlay, 0.5, canvas, 0.5, 0, canvas)

        # Gravitational lensing lines — radial distortion
        lens_overlay = canvas.copy()
        for _ in range(20):
            angle = random.uniform(0, 2 * math.pi)
            r1 = random.uniform(60, 200) * strength
            r2 = r1 + random.uniform(40, 120) * strength
            pt1 = (int(center[0] + math.cos(angle) * r1), int(center[1] + math.sin(angle) * r1))
            pt2 = (int(center[0] + math.cos(angle) * r2), int(center[1] + math.sin(angle) * r2))
            cv2.line(lens_overlay, pt1, pt2, (100, 160, 255), 1, cv2.LINE_AA)
        cv2.addWeighted(lens_overlay, 0.25, canvas, 0.75, 0, canvas)

    # ── Red: APOCALYPTIC shockwave ─────────────────────────────────────

    def _draw_red_shockwave(self, canvas, center, strength):
        overlay = canvas.copy()

        # Multiple expanding shockwave rings — MORE and THICKER
        for i in range(8):
            phase = (self._frame * 0.35 + i * 0.6) % 4.0
            r = int(20 + phase * 200 * strength)
            thickness = max(1, int(8 - phase * 2))
            if r > 5 and thickness > 0:
                alpha_ring = max(0.05, 1.0 - phase / 4.0)
                bright = int(255 * alpha_ring)
                cv2.circle(overlay, center, r, (30, 50, bright), thickness, cv2.LINE_AA)
                # Double ring for density
                cv2.circle(overlay, center, r + 8, (20, 30, int(bright * 0.6)), max(1, thickness // 2), cv2.LINE_AA)

        cv2.addWeighted(overlay, 0.65, canvas, 0.35, 0, canvas)

        # MASSIVE explosive core — multi-layer fiery inferno
        core_overlay = canvas.copy()
        cv2.circle(core_overlay, center, 65, (20, 40, 255), -1, cv2.LINE_AA)
        cv2.circle(core_overlay, center, 50, (40, 70, 255), -1, cv2.LINE_AA)
        cv2.circle(core_overlay, center, 35, (80, 120, 255), -1, cv2.LINE_AA)
        cv2.circle(core_overlay, center, 22, (150, 200, 255), -1, cv2.LINE_AA)
        cv2.circle(core_overlay, center, 12, (220, 240, 255), -1, cv2.LINE_AA)
        cv2.circle(core_overlay, center, 5, (255, 255, 255), -1, cv2.LINE_AA)
        cv2.addWeighted(core_overlay, 0.5, canvas, 0.5, 0, canvas)

        # MASSIVE radial streaks — screen-filling
        streak_overlay = canvas.copy()
        for _ in range(24):
            angle = random.uniform(0, 2 * math.pi)
            length = random.uniform(150, 500) * strength
            end = (int(center[0] + math.cos(angle) * length),
                   int(center[1] + math.sin(angle) * length))
            thickness = random.randint(1, 4)
            bright = random.randint(150, 255)
            cv2.line(streak_overlay, center, end, (40, 60, bright), thickness, cv2.LINE_AA)
        cv2.addWeighted(streak_overlay, 0.4, canvas, 0.6, 0, canvas)

        # Heat distortion — concentric warp rings
        heat_overlay = canvas.copy()
        for i in range(5):
            r = int((100 + i * 80) * strength)
            brightness = int(80 - i * 12)
            if brightness > 0:
                cv2.circle(heat_overlay, center, r, (0, brightness // 2, brightness), 2, cv2.LINE_AA)
        cv2.addWeighted(heat_overlay, 0.2, canvas, 0.8, 0, canvas)

    # ── Purple: ANNIHILATION beam — reality-erasing ────────────────────

    def _draw_purple_beam(self, canvas, origin, direction):
        d = direction
        norm = np.linalg.norm(d)
        if norm < 0.5:
            return
        d = d / norm
        length = 2000  # extends far beyond screen
        end = (int(origin[0] + d[0] * length), int(origin[1] + d[1] * length))
        perp = np.array([-d[1], d[0]])

        # MASSIVE outer destructive glow — screen-warping width
        overlay = canvas.copy()
        cv2.line(overlay, origin, end, (100, 20, 120), 180, cv2.LINE_AA)
        cv2.addWeighted(overlay, 0.25, canvas, 0.75, 0, canvas)

        # Mid beam glow — intense
        overlay2 = canvas.copy()
        cv2.line(overlay2, origin, end, (160, 50, 200), 90, cv2.LINE_AA)
        cv2.addWeighted(overlay2, 0.4, canvas, 0.6, 0, canvas)

        # Inner beam — bright
        overlay3 = canvas.copy()
        cv2.line(overlay3, origin, end, (200, 100, 240), 45, cv2.LINE_AA)
        cv2.addWeighted(overlay3, 0.5, canvas, 0.5, 0, canvas)

        # Core beam — blazing white-purple
        cv2.line(canvas, origin, end, (230, 160, 255), 18, cv2.LINE_AA)
        cv2.line(canvas, origin, end, (245, 210, 255), 8, cv2.LINE_AA)
        cv2.line(canvas, origin, end, (255, 245, 255), 3, cv2.LINE_AA)

        # Origin energy sphere — MASSIVE pulsing
        pulse = 0.8 + 0.2 * math.sin(self._frame * 0.2)
        sphere_r = int(70 * pulse)
        sphere_overlay = canvas.copy()
        cv2.circle(sphere_overlay, origin, sphere_r, (160, 60, 200), -1, cv2.LINE_AA)
        cv2.circle(sphere_overlay, origin, int(sphere_r * 0.7), (200, 120, 240), -1, cv2.LINE_AA)
        cv2.circle(sphere_overlay, origin, int(sphere_r * 0.4), (240, 180, 255), -1, cv2.LINE_AA)
        cv2.circle(sphere_overlay, origin, int(sphere_r * 0.2), (255, 240, 255), -1, cv2.LINE_AA)
        cv2.addWeighted(sphere_overlay, 0.5, canvas, 0.5, 0, canvas)

        # Edge distortion / reality tears along beam
        for i in range(25):
            t = random.uniform(0.03, 0.95)
            side = random.choice([-1, 1])
            base = np.array(origin, dtype=float) + d * t * length
            p1 = base + perp * side * 50
            p2 = p1 + perp * side * random.uniform(40, 120)
            # Zigzag (lightning bolt effect)
            mid = (p1 + p2) / 2 + perp * random.choice([-1, 1]) * random.uniform(10, 30)
            pt1 = tuple(p1.astype(int))
            pt_mid = tuple(mid.astype(int))
            pt2 = tuple(p2.astype(int))
            cv2.line(canvas, pt1, pt_mid, (220, 170, 255), 2, cv2.LINE_AA)
            cv2.line(canvas, pt_mid, pt2, (200, 150, 255), 1, cv2.LINE_AA)

        # Dark void inside beam — the erased reality
        void_overlay = canvas.copy()
        cv2.line(void_overlay, origin, end, (0, 0, 0), 12, cv2.LINE_AA)
        cv2.addWeighted(void_overlay, 0.15, canvas, 0.85, 0, canvas)

    # ── Bridge Arc between two hands ──────────────────────────────────

    def _draw_bridge_arc(self, canvas, pos1, pos2, color):
        """Draw a glowing energy arc between two hand positions."""
        p1 = np.array(pos1, dtype=float)
        p2 = np.array(pos2, dtype=float)
        d = p2 - p1
        dist = np.linalg.norm(d)
        if dist < 20:
            return
        d_norm = d / dist
        perp = np.array([-d_norm[1], d_norm[0]])

        overlay = canvas.copy()
        # Draw curved arc using polyline
        num_pts = 30
        pts = []
        for i in range(num_pts + 1):
            t = i / num_pts
            point = p1 + d * t
            # Sine wave arc
            wave = math.sin(t * math.pi) * dist * 0.25
            pulse = math.sin(self._frame * 0.15 + t * 6) * 15
            offset = perp * (wave + pulse)
            pts.append((int(point[0] + offset[0]), int(point[1] + offset[1])))

        if len(pts) > 1:
            pts_arr = np.array(pts, dtype=np.int32)
            # Outer glow
            cv2.polylines(overlay, [pts_arr], False, tuple(c // 3 for c in color), 12, cv2.LINE_AA)
            cv2.polylines(overlay, [pts_arr], False, tuple(c // 2 for c in color), 6, cv2.LINE_AA)
            cv2.polylines(overlay, [pts_arr], False, color, 2, cv2.LINE_AA)

        # Second arc (mirrored)
        pts2 = []
        for i in range(num_pts + 1):
            t = i / num_pts
            point = p1 + d * t
            wave = -math.sin(t * math.pi) * dist * 0.15
            pulse = math.sin(self._frame * 0.12 + t * 5 + 2) * 10
            offset = perp * (wave + pulse)
            pts2.append((int(point[0] + offset[0]), int(point[1] + offset[1])))

        if len(pts2) > 1:
            pts_arr2 = np.array(pts2, dtype=np.int32)
            cv2.polylines(overlay, [pts_arr2], False, tuple(c // 2 for c in color), 4, cv2.LINE_AA)
            cv2.polylines(overlay, [pts_arr2], False, color, 1, cv2.LINE_AA)

        cv2.addWeighted(overlay, 0.5, canvas, 0.5, 0, canvas)

        # Midpoint energy burst
        mid = tuple(((p1 + p2) / 2).astype(int))
        mid_overlay = canvas.copy()
        pulse_r = int(20 + 8 * math.sin(self._frame * 0.2))
        cv2.circle(mid_overlay, mid, pulse_r, color, -1, cv2.LINE_AA)
        cv2.circle(mid_overlay, mid, pulse_r // 2, (255, 255, 255), -1, cv2.LINE_AA)
        cv2.addWeighted(mid_overlay, 0.3, canvas, 0.7, 0, canvas)

    # ── Chromatic Aberration ───────────────────────────────────────────

    def _apply_chromatic_aberration(self, canvas, offset):
        if offset < 1:
            return canvas
        offset = min(offset, 15)  # cap
        b, g, r = cv2.split(canvas)
        rows, cols = b.shape
        # Shift red channel right/down, blue channel left/up
        M_r = np.float32([[1, 0, offset], [0, 1, offset // 2]])
        M_b = np.float32([[1, 0, -offset], [0, 1, -offset // 2]])
        r_shifted = cv2.warpAffine(r, M_r, (cols, rows))
        b_shifted = cv2.warpAffine(b, M_b, (cols, rows))
        return cv2.merge([b_shifted, g, r_shifted])

    # ── Vignette ─────────────────────────────────────────────────────────

    def _apply_vignette(self, canvas):
        canvas = (canvas * self._vignette_mask[:, :, np.newaxis]).astype(np.uint8)
        return canvas
