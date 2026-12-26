"""Vector geometry helpers for joint-angle calculation and signal smoothing."""

from __future__ import annotations

import math
from typing import Dict, Optional

from .landmarks import Keypoint


def calculate_angle(
    a: Keypoint,
    b: Keypoint,
    c: Keypoint,
    *,
    use_3d: bool = False,
) -> float:
    """Calculate the interior joint angle ABC (vertex at ``b``) in degrees.

    Uses the clamped dot-product formula so floating-point precision never
    triggers ``ValueError`` in ``math.acos``. Raises ``ValueError`` if either
    segment has zero length.
    """
    bax = a.x - b.x
    bay = a.y - b.y
    baz = (a.z - b.z) if use_3d else 0.0

    bcx = c.x - b.x
    bcy = c.y - b.y
    bcz = (c.z - b.z) if use_3d else 0.0

    mag_ba = math.sqrt(bax * bax + bay * bay + baz * baz)
    mag_bc = math.sqrt(bcx * bcx + bcy * bcy + bcz * bcz)

    if mag_ba == 0.0 or mag_bc == 0.0:
        raise ValueError("Cannot compute joint angle with a zero-length bone segment.")

    dot = bax * bcx + bay * bcy + baz * bcz
    cosine = max(-1.0, min(1.0, dot / (mag_ba * mag_bc)))
    return math.degrees(math.acos(cosine))


def bilateral_asymmetry(left_deg: Optional[float], right_deg: Optional[float]) -> Optional[float]:
    """Return the absolute angle difference in degrees between left and right sides."""
    if left_deg is None or right_deg is None:
        return None
    return abs(left_deg - right_deg)


class AngleSmoother:
    """Per-joint Exponential Moving Average (EMA) smoother to reduce landmark jitter."""

    def __init__(self, alpha: float = 0.35) -> None:
        if not 0.0 < alpha <= 1.0:
            raise ValueError("alpha must be in the interval (0, 1].")
        self.alpha = alpha
        self._state: Dict[str, float] = {}

    def update(self, joint: str, value_deg: float) -> float:
        """Update and return the smoothed angle for ``joint``."""
        if joint not in self._state:
            self._state[joint] = value_deg
        else:
            self._state[joint] = self.alpha * value_deg + (1.0 - self.alpha) * self._state[joint]
        return self._state[joint]

    def reset(self) -> None:
        """Clear all stored joint filter states."""
        self._state.clear()
