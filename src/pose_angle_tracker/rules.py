"""Validated posture and repetition rules for supported rehabilitation exercises."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple


@dataclass(frozen=True)
class FormCheck:
    """Angle range check for a posture safety or quality cue."""

    name: str
    joint: str
    min_deg: float
    max_deg: float
    severity: str  # "warning" | "critical"
    cue: str


@dataclass(frozen=True)
class ExerciseRule:
    """Declarative specification for an exercise's tracked joints and thresholds."""

    key: str
    display_name: str
    description: str
    # Map of joint_name -> (point_a, vertex_b, point_c)
    joints: Dict[str, Tuple[str, str, str]]
    # Primary joint used by the repetition state machine.
    primary_joint: str
    # Optional mirrored joint pair checked for bilateral symmetry.
    symmetry_pair: Tuple[str, str] | None
    max_asymmetry_deg: float
    # Hysteresis thresholds for rep counting.
    down_threshold_deg: float
    up_threshold_deg: float
    # Whether the exercise starts extended (high angle -> flex -> extend) or vice versa.
    decreasing_to_peak: bool
    # Posture validation rules evaluated on every frame (or during active phase).
    form_checks: Tuple[FormCheck, ...]


EXERCISE_RULES: Dict[str, ExerciseRule] = {
    "squat": ExerciseRule(
        key="squat",
        display_name="Bodyweight Squat",
        description="Tracks bilateral knee flexion, torso inclination, symmetry, and full rep depth.",
        joints={
            "left_knee": ("left_hip", "left_knee", "left_ankle"),
            "right_knee": ("right_hip", "right_knee", "right_ankle"),
            "torso_hip": ("left_shoulder", "left_hip", "left_knee"),
        },
        primary_joint="left_knee",
        symmetry_pair=("left_knee", "right_knee"),
        max_asymmetry_deg=12.0,
        down_threshold_deg=105.0,
        up_threshold_deg=160.0,
        decreasing_to_peak=True,
        form_checks=(
            FormCheck(
                name="torso_lean",
                joint="torso_hip",
                min_deg=60.0,
                max_deg=180.0,
                severity="warning",
                cue="Keep your chest up and avoid excessive forward lean.",
            ),
            FormCheck(
                name="deep_knee_strain",
                joint="left_knee",
                min_deg=60.0,
                max_deg=180.0,
                severity="critical",
                cue="Avoid collapsing too deeply past safe knee flexion.",
            ),
        ),
    ),
    "bicep_curl": ExerciseRule(
        key="bicep_curl",
        display_name="Bicep Curl",
        description="Tracks elbow flexion and bilateral symmetry for controlled curl repetitions.",
        joints={
            "left_elbow": ("left_shoulder", "left_elbow", "left_wrist"),
            "right_elbow": ("right_shoulder", "right_elbow", "right_wrist"),
            "left_shoulder_swing": ("left_hip", "left_shoulder", "left_elbow"),
        },
        primary_joint="left_elbow",
        symmetry_pair=("left_elbow", "right_elbow"),
        max_asymmetry_deg=15.0,
        down_threshold_deg=55.0,
        up_threshold_deg=150.0,
        decreasing_to_peak=True,
        form_checks=(
            FormCheck(
                name="elbow_drift",
                joint="left_shoulder_swing",
                min_deg=0.0,
                max_deg=35.0,
                severity="warning",
                cue="Keep your upper arm tucked close to your torso.",
            ),
        ),
    ),
    "shoulder_press": ExerciseRule(
        key="shoulder_press",
        display_name="Overhead Shoulder Press",
        description="Tracks elbow lockout extension and shoulder alignment overhead.",
        joints={
            "left_elbow": ("left_shoulder", "left_elbow", "left_wrist"),
            "right_elbow": ("right_shoulder", "right_elbow", "right_wrist"),
        },
        primary_joint="left_elbow",
        symmetry_pair=("left_elbow", "right_elbow"),
        max_asymmetry_deg=15.0,
        down_threshold_deg=90.0,
        up_threshold_deg=160.0,
        decreasing_to_peak=False,
        form_checks=(
            FormCheck(
                name="elbow_drop",
                joint="left_elbow",
                min_deg=65.0,
                max_deg=180.0,
                severity="warning",
                cue="Avoid dropping your elbows too low at the bottom of the press.",
            ),
        ),
    ),
    "neck_posture": ExerciseRule(
        key="neck_posture",
        display_name="Seated Neck & Posture Check",
        description="Monitors ear-shoulder-hip alignment to detect forward-head posture.",
        joints={
            "left_neck_alignment": ("left_ear", "left_shoulder", "left_hip"),
            "right_neck_alignment": ("right_ear", "right_shoulder", "right_hip"),
        },
        primary_joint="left_neck_alignment",
        symmetry_pair=("left_neck_alignment", "right_neck_alignment"),
        max_asymmetry_deg=10.0,
        down_threshold_deg=150.0,
        up_threshold_deg=170.0,
        decreasing_to_peak=True,
        form_checks=(
            FormCheck(
                name="forward_head",
                joint="left_neck_alignment",
                min_deg=155.0,
                max_deg=180.0,
                severity="warning",
                cue="Align your ears over your shoulders to reduce neck strain.",
            ),
        ),
    ),
}


def get_exercise_rule(key: str) -> ExerciseRule:
    """Return the ExerciseRule for ``key`` or raise a helpful ValueError."""
    normalized = key.strip().lower()
    if normalized not in EXERCISE_RULES:
        supported = ", ".join(sorted(EXERCISE_RULES))
        raise ValueError(f"Unsupported exercise '{key}'. Choose from: {supported}.")
    return EXERCISE_RULES[normalized]
