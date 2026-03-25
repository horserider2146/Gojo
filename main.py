"""
Gesture-Controlled Visualizer for Gojo's Cursed Techniques
===========================================================

Controls:
  Open palm   → Infinity (distortion field, slows particles)
  Pinch       → Blue (attraction vortex)
  Fist        → Red (repulsion shockwave)
  Two hands   → Purple (hollow beam — one pinch + one fist)

  Q / ESC     → Quit
  D           → Toggle debug overlay
"""

import time
import cv2

from modules.camera import Camera
from modules.hand_tracking import HandTracker
from modules.gesture_engine import GestureEngine
from modules.physics_engine import PhysicsEngine
from modules.power_engine import PowerEngine
from modules.renderer import Renderer
from modules.display import Display


def main():
    WIDTH, HEIGHT = 1280, 720

    camera = Camera(width=WIDTH, height=HEIGHT)
    tracker = HandTracker(max_hands=2)
    gesture = GestureEngine()
    physics = PhysicsEngine(WIDTH, HEIGHT)
    power = PowerEngine(physics)
    renderer = Renderer(WIDTH, HEIGHT)
    display = Display()

    debug = False
    prev_time = time.time()

    print("Starting Gojo Visualizer — press Q or ESC to quit, D for debug")

    while True:
        frame = camera.read()
        if frame is None:
            break

        # Resize to target if camera gives different resolution
        h, w = frame.shape[:2]
        if (w, h) != (WIDTH, HEIGHT):
            frame = cv2.resize(frame, (WIDTH, HEIGHT))

        # Delta time
        now = time.time()
        dt = now - prev_time
        prev_time = now
        dt = min(dt, 0.05)  # cap to avoid physics explosions on lag spikes

        # Pipeline
        hands = tracker.process(frame)
        state = gesture.update(hands)
        power.update(state, dt)
        physics.update(dt)
        canvas = renderer.render(frame, state, physics,
                                  flash_intensity=power.flash_intensity,
                                  flash_color=power.flash_color)
        canvas = display.compose(canvas, state, debug=debug)

        cv2.imshow("Gojo - Cursed Technique Visualizer", canvas)

        key = cv2.waitKey(1) & 0xFF
        if key in (ord("q"), 27):  # Q or ESC
            break
        elif key == ord("d"):
            debug = not debug

    camera.release()
    tracker.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
