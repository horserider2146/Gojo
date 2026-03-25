"""Display Layer — dramatic cinematic HUD inspired by SAT0RU."""

import time
import math
import cv2
import numpy as np

from .gesture_engine import Power, GestureState


# Color map for power labels (BGR)
_POWER_COLORS = {
    Power.NONE: (180, 180, 180),
    Power.INFINITY: (255, 230, 200),
    Power.BLUE: (255, 200, 120),
    Power.RED: (80, 80, 255),
    Power.PURPLE: (255, 100, 220),
}

_POWER_NAMES = {
    Power.NONE: "CURSED ENERGY",
    Power.INFINITY: "LIMITLESS: INFINITY",
    Power.BLUE: "CURSED TECHNIQUE LAPSE: BLUE",
    Power.RED: "CURSED TECHNIQUE REVERSAL: RED",
    Power.PURPLE: "HOLLOW TECHNIQUE: PURPLE",
}

_POWER_KANJI = {
    Power.NONE: "",
    Power.INFINITY: "MUGEN",
    Power.BLUE: "AO",
    Power.RED: "AKA",
    Power.PURPLE: "MURASAKI",
}


class Display:
    def __init__(self):
        self._prev_time = time.time()
        self._fps = 0.0
        self._frame = 0
        self._power_alpha = 0.0  # for fade-in effect on power name

    def compose(self, canvas: np.ndarray, state: GestureState, debug=False) -> np.ndarray:
        """Add cinematic HUD elements and return final frame."""
        self._frame += 1
        now = time.time()
        dt = now - self._prev_time
        self._prev_time = now
        self._fps = self._fps * 0.9 + (1.0 / max(dt, 1e-6)) * 0.1

        h, w = canvas.shape[:2]

        # Power indicator — large, dramatic, top-center
        name = _POWER_NAMES[state.power]
        color = _POWER_COLORS[state.power]
        kanji = _POWER_KANJI[state.power]

        if state.power != Power.NONE:
            self._power_alpha = min(1.0, self._power_alpha + 0.15)
        else:
            self._power_alpha = max(0.0, self._power_alpha - 0.05)

        if self._power_alpha > 0.05:
            # Pulsing glow effect on text
            pulse = 0.8 + 0.2 * math.sin(self._frame * 0.1)
            alpha_color = tuple(int(c * self._power_alpha * pulse) for c in color)

            # Main technique name — top area
            text_size = cv2.getTextSize(name, cv2.FONT_HERSHEY_SIMPLEX, 0.8, 2)[0]
            text_x = (w - text_size[0]) // 2
            # Shadow
            cv2.putText(canvas, name, (text_x + 2, 52),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 3, cv2.LINE_AA)
            cv2.putText(canvas, name, (text_x, 50),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, alpha_color, 2, cv2.LINE_AA)

            # Kanji subtitle
            if kanji:
                kanji_size = cv2.getTextSize(kanji, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)[0]
                kanji_x = (w - kanji_size[0]) // 2
                cv2.putText(canvas, kanji, (kanji_x, 75),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                           tuple(int(c * 0.6) for c in alpha_color), 1, cv2.LINE_AA)

            # Decorative lines flanking the title
            line_y = 58
            line_len = 80
            gap = text_size[0] // 2 + 20
            center_x = w // 2
            line_color = tuple(int(c * 0.4 * self._power_alpha) for c in color)
            cv2.line(canvas, (center_x - gap - line_len, line_y), (center_x - gap, line_y),
                    line_color, 1, cv2.LINE_AA)
            cv2.line(canvas, (center_x + gap, line_y), (center_x + gap + line_len, line_y),
                    line_color, 1, cv2.LINE_AA)

        # Bottom HUD bar
        bar_y = h - 45
        # Confidence bar — sleeker
        bar_w = int(250 * state.confidence)
        if bar_w > 0:
            # Gradient-like bar
            for i in range(bar_w):
                t = i / max(bar_w, 1)
                c = tuple(int(cv * t) for cv in color)
                cv2.line(canvas, (30 + i, bar_y), (30 + i, bar_y + 8), c, 1)
        cv2.rectangle(canvas, (30, bar_y), (280, bar_y + 8), (60, 60, 60), 1)

        # Power name (bottom left)
        bottom_name = name if state.power != Power.NONE else "---"
        cv2.putText(canvas, bottom_name, (30, h - 15),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 1, cv2.LINE_AA)

        # FPS (top right, subtle)
        fps_color = (0, 180, 0) if self._fps > 25 else (0, 180, 180) if self._fps > 15 else (0, 0, 200)
        cv2.putText(canvas, f"{int(self._fps)} FPS", (w - 100, 25),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.45, fps_color, 1, cv2.LINE_AA)

        if debug:
            cv2.putText(canvas, f"particles: {state.strength:.2f}", (w - 200, 50),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.4, (180, 180, 180), 1)

        return canvas
