"""Unit tests for ExerciseSessionEvaluator, rep counting, and posture cues."""

from __future__ import annotations

import math
import unittest

from pose_angle_tracker import ExerciseSessionEvaluator, Keypoint, PoseFrame, get_exercise_rule


def _make_knee_points(angle_deg: float, offset_x: float = 0.0) -> tuple[Keypoint, Keypoint, Keypoint]:
    """Construct hip, knee (vertex), and ankle with an exact interior knee angle."""
    knee = Keypoint(x=offset_x, y=0.0)
    ankle = Keypoint(x=offset_x, y=-1.0)
    rad = math.radians(angle_deg)
    hip = Keypoint(x=offset_x + math.sin(rad), y=-math.cos(rad))
    return hip, knee, ankle


def _squat_frame(ts: float, left_knee: float, right_knee: float, torso_angle: float = 150.0) -> PoseFrame:
    lh, lk, la = _make_knee_points(left_knee, offset_x=0.0)
    rh, rk, ra = _make_knee_points(right_knee, offset_x=0.3)
    # Build shoulder relative to left hip/knee direction
    hkx = lk.x - lh.x
    hky = lk.y - lh.y
    base = math.atan2(hky, hkx)
    sh_ang = base + math.radians(torso_angle)
    ls = Keypoint(x=lh.x + math.cos(sh_ang), y=lh.y + math.sin(sh_ang))
    return PoseFrame(
        timestamp_s=ts,
        keypoints={
            "left_hip": lh,
            "left_knee": lk,
            "left_ankle": la,
            "right_hip": rh,
            "right_knee": rk,
            "right_ankle": ra,
            "left_shoulder": ls,
        },
    )


class TestEvaluator(unittest.TestCase):
    def test_counts_two_clean_squat_reps(self) -> None:
        rule = get_exercise_rule("squat")
        evaluator = ExerciseSessionEvaluator(rule, smoothing_alpha=1.0)
        sequence = [175, 140, 95, 130, 172, 168, 120, 90, 135, 170]
        frames = [_squat_frame(i * 0.2, ang, ang, torso_angle=135.0) for i, ang in enumerate(sequence)]
        report = evaluator.evaluate_session(frames)
        self.assertEqual(report.completed_reps, 2)
        self.assertEqual(report.critical_frames, 0)
        self.assertEqual(report.warning_frames, 0)

    def test_detects_asymmetry_and_torso_lean(self) -> None:
        rule = get_exercise_rule("squat")
        evaluator = ExerciseSessionEvaluator(rule, smoothing_alpha=1.0)
        frames = [
            _squat_frame(0.0, 90.0, 115.0, torso_angle=45.0),
        ]
        report = evaluator.evaluate_session(frames)
        self.assertEqual(report.warning_frames, 1)
        self.assertIn("bilateral_asymmetry", report.cue_counts)
        self.assertIn("torso_lean", report.cue_counts)

    def test_detects_deep_knee_critical_alert(self) -> None:
        rule = get_exercise_rule("squat")
        evaluator = ExerciseSessionEvaluator(rule, smoothing_alpha=1.0)
        frames = [_squat_frame(0.0, 48.0, 50.0, torso_angle=120.0)]
        report = evaluator.evaluate_session(frames)
        self.assertEqual(report.critical_frames, 1)
        self.assertIn("deep_knee_strain", report.cue_counts)

    def test_unknown_exercise_raises(self) -> None:
        with self.assertRaises(ValueError):
            get_exercise_rule("burpee_backflip")


if __name__ == "__main__":
    unittest.main()
