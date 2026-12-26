"""MediaPipe BlazePose 33-keypoint landmark definitions and frame models."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Mapping, Optional

# Standard MediaPipe BlazePose 33 body landmark indices.
BLAZEPOSE_LANDMARKS: Dict[str, int] = {
    "nose": 0,
    "left_eye_inner": 1,
    "left_eye": 2,
    "left_eye_outer": 3,
    "right_eye_inner": 4,
    "right_eye": 5,
    "right_eye_outer": 6,
    "left_ear": 7,
    "right_ear": 8,
    "mouth_left": 9,
    "mouth_right": 10,
    "left_shoulder": 11,
    "right_shoulder": 12,
    "left_elbow": 13,
    "right_elbow": 14,
    "left_wrist": 15,
    "right_wrist": 16,
    "left_pinky": 17,
    "right_pinky": 18,
    "left_index": 19,
    "right_index": 20,
    "left_thumb": 21,
    "right_thumb": 22,
    "left_hip": 23,
    "right_hip": 24,
    "left_knee": 25,
    "right_knee": 26,
    "left_ankle": 27,
    "right_ankle": 28,
    "left_heel": 29,
    "right_heel": 30,
    "left_foot_index": 31,
    "right_foot_index": 32,
}


@dataclass(frozen=True)
class Keypoint:
    """Single 2D/3D pose landmark with optional visibility score."""

    x: float
    y: float
    z: float = 0.0
    visibility: float = 1.0

    def is_visible(self, min_visibility: float = 0.5) -> bool:
        """Return True if the landmark meets the confidence threshold."""
        return self.visibility >= min_visibility


@dataclass(frozen=True)
class PoseFrame:
    """Timestamped frame containing named pose keypoints."""

    timestamp_s: float
    keypoints: Mapping[str, Keypoint] = field(default_factory=dict)

    def get(self, name: str, min_visibility: float = 0.5) -> Optional[Keypoint]:
        """Return the named keypoint if present and sufficiently visible."""
        kp = self.keypoints.get(name)
        if kp is None or not kp.is_visible(min_visibility):
            return None
        return kp

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "PoseFrame":
        """Build a PoseFrame from a JSON-compatible dictionary."""
        timestamp_s = float(data["timestamp_s"])  # type: ignore[arg-type]
        raw_points = data.get("keypoints", {})
        if not isinstance(raw_points, Mapping):
            raise ValueError("'keypoints' must be a mapping of landmark names to coordinates.")

        keypoints: Dict[str, Keypoint] = {}
        for name, coords in raw_points.items():
            if not isinstance(coords, Mapping):
                raise ValueError(f"Keypoint '{name}' must be an object with x/y coordinates.")
            keypoints[str(name)] = Keypoint(
                x=float(coords["x"]),
                y=float(coords["y"]),
                z=float(coords.get("z", 0.0)),
                visibility=float(coords.get("visibility", 1.0)),
            )
        return cls(timestamp_s=timestamp_s, keypoints=keypoints)
