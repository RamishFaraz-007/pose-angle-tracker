"""Frame-by-frame posture evaluation and hysteresis-based repetition counter."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional

from .geometry import AngleSmoother, bilateral_asymmetry, calculate_angle
from .landmarks import PoseFrame
from .rules import ExerciseRule


@dataclass(frozen=True)
class FeedbackItem:
    """Actionable posture or symmetry feedback message."""

    check: str
    severity: str
    joint: str
    angle_deg: float
    cue: str


@dataclass(frozen=True)
class FrameAnalysis:
    """Evaluated angles, rep count, phase, and posture feedback for one frame."""

    timestamp_s: float
    angles_deg: Dict[str, float]
    asymmetry_deg: Optional[float]
    phase: str
    rep_count: int
    feedback: List[FeedbackItem] = field(default_factory=list)


@dataclass(frozen=True)
class SessionReport:
    """Summary metrics and per-frame results for a complete exercise session."""

    exercise: str
    display_name: str
    total_frames: int
    duration_s: float
    completed_reps: int
    warning_frames: int
    critical_frames: int
    max_asymmetry_deg: Optional[float]
    angle_summary: Dict[str, Dict[str, float]]
    cue_counts: Dict[str, int]
    frames: List[FrameAnalysis]

    def to_summary_dict(self) -> Dict[str, object]:
        """Serialize the session summary into a JSON-compatible dictionary."""
        return {
            "exercise": self.exercise,
            "display_name": self.display_name,
            "total_frames": self.total_frames,
            "duration_s": round(self.duration_s, 3),
            "completed_reps": self.completed_reps,
            "warning_frames": self.warning_frames,
            "critical_frames": self.critical_frames,
            "max_asymmetry_deg": (
                round(self.max_asymmetry_deg, 2) if self.max_asymmetry_deg is not None else None
            ),
            "angle_summary": self.angle_summary,
            "cue_counts": self.cue_counts,
        }


class ExerciseSessionEvaluator:
    """Stateful evaluator that smooths angles, counts reps, and checks form."""

    def __init__(
        self,
        rule: ExerciseRule,
        *,
        min_visibility: float = 0.5,
        smoothing_alpha: float = 0.4,
        use_3d: bool = False,
    ) -> None:
        self.rule = rule
        self.min_visibility = min_visibility
        self.use_3d = use_3d
        self.smoother = AngleSmoother(alpha=smoothing_alpha)
        self.rep_count = 0
        self.phase = "ready"

    def reset(self) -> None:
        """Reset repetition state and EMA smoother buffers."""
        self.smoother.reset()
        self.rep_count = 0
        self.phase = "ready"

    def _update_rep_state(self, primary_angle: float) -> None:
        if self.rule.decreasing_to_peak:
            # Example: squat/bicep curl (starts extended >= up_threshold, peaks <= down_threshold)
            if primary_angle <= self.rule.down_threshold_deg:
                self.phase = "active"
            elif primary_angle >= self.rule.up_threshold_deg:
                if self.phase == "active":
                    self.rep_count += 1
                self.phase = "ready"
        else:
            # Example: shoulder press (starts flexed <= down_threshold, peaks >= up_threshold)
            if primary_angle >= self.rule.up_threshold_deg:
                self.phase = "active"
            elif primary_angle <= self.rule.down_threshold_deg:
                if self.phase == "active":
                    self.rep_count += 1
                self.phase = "ready"

    def process_frame(self, frame: PoseFrame) -> FrameAnalysis:
        """Analyze one PoseFrame and update internal rep/smoothing state."""
        angles: Dict[str, float] = {}
        for joint_name, (a_name, b_name, c_name) in self.rule.joints.items():
            a = frame.get(a_name, self.min_visibility)
            b = frame.get(b_name, self.min_visibility)
            c = frame.get(c_name, self.min_visibility)
            if a is None or b is None or c is None:
                continue
            try:
                raw_angle = calculate_angle(a, b, c, use_3d=self.use_3d)
            except ValueError:
                continue
            angles[joint_name] = round(self.smoother.update(joint_name, raw_angle), 2)

        primary_angle = angles.get(self.rule.primary_joint)
        if primary_angle is not None:
            self._update_rep_state(primary_angle)

        asymmetry: Optional[float] = None
        feedback: List[FeedbackItem] = []

        if self.rule.symmetry_pair is not None:
            left_name, right_name = self.rule.symmetry_pair
            asym = bilateral_asymmetry(angles.get(left_name), angles.get(right_name))
            if asym is not None:
                asymmetry = round(asym, 2)
                if asym > self.rule.max_asymmetry_deg:
                    feedback.append(
                        FeedbackItem(
                            check="bilateral_asymmetry",
                            severity="warning",
                            joint=f"{left_name}/{right_name}",
                            angle_deg=asymmetry,
                            cue=(
                                f"Balance left and right sides "
                                f"(difference {asymmetry:.1f}° exceeds {self.rule.max_asymmetry_deg:.1f}°)."
                            ),
                        )
                    )

        for check in self.rule.form_checks:
            angle = angles.get(check.joint)
            if angle is None:
                continue
            if angle < check.min_deg or angle > check.max_deg:
                feedback.append(
                    FeedbackItem(
                        check=check.name,
                        severity=check.severity,
                        joint=check.joint,
                        angle_deg=angle,
                        cue=check.cue,
                    )
                )

        return FrameAnalysis(
            timestamp_s=frame.timestamp_s,
            angles_deg=angles,
            asymmetry_deg=asymmetry,
            phase=self.phase,
            rep_count=self.rep_count,
            feedback=feedback,
        )

    def evaluate_session(self, frames: Iterable[PoseFrame]) -> SessionReport:
        """Process a sequence of PoseFrames and produce a complete SessionReport."""
        self.reset()
        analyses = [self.process_frame(frame) for frame in frames]

        duration_s = (
            max(0.0, analyses[-1].timestamp_s - analyses[0].timestamp_s) if analyses else 0.0
        )
        warning_frames = sum(
            1 for item in analyses if any(f.severity == "warning" for f in item.feedback)
        )
        critical_frames = sum(
            1 for item in analyses if any(f.severity == "critical" for f in item.feedback)
        )
        asym_values = [item.asymmetry_deg for item in analyses if item.asymmetry_deg is not None]
        max_asym = max(asym_values) if asym_values else None

        joint_buckets: Dict[str, List[float]] = {}
        cue_counts: Dict[str, int] = {}
        for item in analyses:
            for joint, angle in item.angles_deg.items():
                joint_buckets.setdefault(joint, []).append(angle)
            for fb in item.feedback:
                cue_counts[fb.check] = cue_counts.get(fb.check, 0) + 1

        angle_summary: Dict[str, Dict[str, float]] = {}
        for joint, values in joint_buckets.items():
            angle_summary[joint] = {
                "min_deg": round(min(values), 2),
                "max_deg": round(max(values), 2),
                "avg_deg": round(sum(values) / len(values), 2),
            }

        return SessionReport(
            exercise=self.rule.key,
            display_name=self.rule.display_name,
            total_frames=len(analyses),
            duration_s=duration_s,
            completed_reps=self.rep_count,
            warning_frames=warning_frames,
            critical_frames=critical_frames,
            max_asymmetry_deg=max_asym,
            angle_summary=angle_summary,
            cue_counts=cue_counts,
            frames=analyses,
        )
