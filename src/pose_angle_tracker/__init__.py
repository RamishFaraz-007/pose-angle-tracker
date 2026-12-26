"""Core public API for pose-angle-tracker."""

from .evaluator import ExerciseSessionEvaluator, FeedbackItem, FrameAnalysis, SessionReport
from .geometry import AngleSmoother, bilateral_asymmetry, calculate_angle
from .landmarks import BLAZEPOSE_LANDMARKS, Keypoint, PoseFrame
from .rules import EXERCISE_RULES, ExerciseRule, FormCheck, get_exercise_rule

__all__ = [
    "BLAZEPOSE_LANDMARKS",
    "EXERCISE_RULES",
    "AngleSmoother",
    "ExerciseRule",
    "ExerciseSessionEvaluator",
    "FeedbackItem",
    "FormCheck",
    "FrameAnalysis",
    "Keypoint",
    "PoseFrame",
    "SessionReport",
    "bilateral_asymmetry",
    "calculate_angle",
    "get_exercise_rule",
]

__version__ = "0.1.0"
