"""Gesture Recognition Engine — converts hand landmarks into power actions.
Supports TWO-HAND tracking for all gestures (not just Purple)."""

from collections import deque
from enum import Enum, auto
import numpy as np

from .hand_tracking import HandData


class Power(Enum):
    NONE = auto()
    INFINITY = auto()   # open palm
    BLUE = auto()       # pinch
    RED = auto()        # fist
    PURPLE = auto()     # two-hand sync (one Blue + one Red)


class GestureState:
    __slots__ = ("power", "confidence", "position", "direction", "strength",
                 "num_hands", "second_position", "hand_positions")

    def __init__(self):
        self.power: Power = Power.NONE
        self.confidence: float = 0.0
        self.position: np.ndarray = np.zeros(2)       # primary hand pixel center
        self.second_position: np.ndarray | None = None  # second hand (if both active)
        self.hand_positions: list[np.ndarray] = []      # ALL hand positions
        self.direction: np.ndarray = np.zeros(2)        # motion vector
        self.strength: float = 0.0                      # 0-1 intensity
        self.num_hands: int = 0                         # how many hands detected


# ── helpers ──────────────────────────────────────────────────────────────

def _finger_is_open(lm: np.ndarray, tip: int, pip: int) -> bool:
    """True if finger tip is farther from wrist than pip joint (extended)."""
    wrist = lm[0]
    return float(np.linalg.norm(lm[tip] - wrist)) > float(np.linalg.norm(lm[pip] - wrist))


def _fingers_open(lm: np.ndarray) -> list[bool]:
    """Return open/closed state for [thumb, index, middle, ring, pinky]."""
    thumb_open = float(np.linalg.norm(lm[4] - lm[2])) > float(np.linalg.norm(lm[3] - lm[2]))
    return [
        thumb_open,
        _finger_is_open(lm, 8, 6),
        _finger_is_open(lm, 12, 10),
        _finger_is_open(lm, 16, 14),
        _finger_is_open(lm, 20, 18),
    ]


def _pinch_distance(lm: np.ndarray) -> float:
    """Normalised distance between thumb tip and index tip."""
    return float(np.linalg.norm(lm[4] - lm[8]))


# ── main engine ──────────────────────────────────────────────────────────

class GestureEngine:
    BUFFER_SIZE = 8

    def __init__(self):
        self._history: deque[Power] = deque(maxlen=self.BUFFER_SIZE)
        self._prev_pos: dict[str, np.ndarray] = {}

    def _classify_single(self, hand: HandData) -> Power:
        lm = hand.landmarks
        fingers = _fingers_open(lm)
        open_count = sum(fingers)

        # Pinch: thumb + index close
        if _pinch_distance(lm) < 0.05:
            return Power.BLUE

        # Fist: all fingers closed
        if open_count <= 1:
            return Power.RED

        # Open palm: 4-5 fingers open
        if open_count >= 4:
            return Power.INFINITY

        return Power.NONE

    def update(self, hands: list[HandData]) -> GestureState:
        state = GestureState()

        if not hands:
            self._history.append(Power.NONE)
            state.power = self._smooth()
            return state

        state.num_hands = len(hands)

        # Classify ALL hands
        hand_powers = [(self._classify_single(h), h) for h in hands]

        # ── Two-hand detection ──────────────────────────────────────────
        if len(hands) >= 2:
            powers = [hp[0] for hp in hand_powers]

            # PURPLE: one Blue + one Red (highest priority)
            if Power.BLUE in powers and Power.RED in powers:
                self._history.append(Power.PURPLE)
                state.power = self._smooth()
                bi = powers.index(Power.BLUE)
                ri = powers.index(Power.RED)
                blue_pos = hands[bi].pixel_landmarks[9].astype(float)
                red_pos = hands[ri].pixel_landmarks[9].astype(float)
                state.position = (blue_pos + red_pos) / 2.0
                state.second_position = None  # Purple uses direction instead
                state.hand_positions = [blue_pos, red_pos]
                d = red_pos - blue_pos
                norm = np.linalg.norm(d)
                state.direction = d / norm if norm > 1 else np.array([1.0, 0.0])
                state.strength = 1.0
                state.confidence = min(hands[0].confidence, hands[1].confidence)
                self._update_prev_pos(hands)
                return state

            # TWO HANDS SAME GESTURE — both contribute!
            # Find majority gesture among the two hands
            from collections import Counter
            counts = Counter(powers)
            dominant_power, count = counts.most_common(1)[0]

            if dominant_power != Power.NONE and count >= 2:
                # Both hands doing the same gesture!
                self._history.append(dominant_power)
                state.power = self._smooth()

                # Both hand positions
                matching_hands = [h for p, h in hand_powers if p == dominant_power]
                pos1 = matching_hands[0].pixel_landmarks[9].astype(float)
                pos2 = matching_hands[1].pixel_landmarks[9].astype(float)

                state.position = pos1
                state.second_position = pos2
                state.hand_positions = [pos1, pos2]
                state.confidence = min(matching_hands[0].confidence, matching_hands[1].confidence)

                # Strength boost for two hands — MORE POWERFUL
                if dominant_power == Power.BLUE:
                    avg_pinch = sum(_pinch_distance(h.landmarks) for h in matching_hands) / 2
                    state.strength = max(0.0, min(1.0, 1.0 - avg_pinch / 0.05)) * 1.3
                elif dominant_power == Power.RED:
                    state.strength = 1.3  # 30% stronger with two fists
                elif dominant_power == Power.INFINITY:
                    state.strength = 0.9  # Stronger infinity with two palms

                # Direction from motion
                for h in matching_hands:
                    key = h.hand_type
                    if key in self._prev_pos:
                        state.direction += pos1 - self._prev_pos[key]
                        break

                self._update_prev_pos(hands)
                return state

            # Two hands but DIFFERENT non-Purple gestures — use dominant
            if dominant_power != Power.NONE:
                self._history.append(dominant_power)
                state.power = self._smooth()
                matching = [h for p, h in hand_powers if p == dominant_power]
                other = [h for p, h in hand_powers if p != dominant_power and p != Power.NONE]

                state.position = matching[0].pixel_landmarks[9].astype(float)
                if other:
                    state.second_position = other[0].pixel_landmarks[9].astype(float)
                    state.hand_positions = [state.position, state.second_position]
                else:
                    state.hand_positions = [state.position]
                state.confidence = matching[0].confidence
                state.strength = self._compute_strength(dominant_power, matching[0])

                self._update_prev_pos(hands)
                return state

        # ── Single-hand fallback ────────────────────────────────────────
        hand = max(hands, key=lambda h: h.confidence)
        raw = self._classify_single(hand)
        self._history.append(raw)
        state.power = self._smooth()
        state.position = hand.pixel_landmarks[9].astype(float)
        state.hand_positions = [state.position]
        state.confidence = hand.confidence

        # Motion vector
        key = hand.hand_type
        if key in self._prev_pos:
            state.direction = state.position - self._prev_pos[key]
        self._update_prev_pos(hands)

        state.strength = self._compute_strength(raw, hand)
        return state

    def _compute_strength(self, power: Power, hand: HandData) -> float:
        if power == Power.BLUE:
            return max(0.0, 1.0 - _pinch_distance(hand.landmarks) / 0.05)
        elif power == Power.RED:
            return 1.0
        elif power == Power.INFINITY:
            return 0.6
        return 0.0

    def _update_prev_pos(self, hands: list[HandData]):
        for h in hands:
            self._prev_pos[h.hand_type] = h.pixel_landmarks[9].astype(float)

    def _smooth(self) -> Power:
        """Majority vote over recent history for temporal smoothing."""
        if not self._history:
            return Power.NONE
        from collections import Counter
        counts = Counter(self._history)
        best, _ = counts.most_common(1)[0]
        return best
