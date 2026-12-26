"""Unit tests for vector geometry, symmetry checks, and EMA smoothing."""

from __future__ import annotations

import math
import unittest

from pose_angle_tracker import AngleSmoother, Keypoint, bilateral_asymmetry, calculate_angle


class TestGeometry(unittest.TestCase):
    def test_right_angle_2d(self) -> None:
        a = Keypoint(x=0.0, y=1.0)
        b = Keypoint(x=0.0, y=0.0)
        c = Keypoint(x=1.0, y=0.0)
        self.assertAlmostEqual(calculate_angle(a, b, c), 90.0, places=5)

    def test_straight_angle_2d(self) -> None:
        a = Keypoint(x=-1.0, y=0.0)
        b = Keypoint(x=0.0, y=0.0)
        c = Keypoint(x=1.0, y=0.0)
        self.assertAlmostEqual(calculate_angle(a, b, c), 180.0, places=5)

    def test_right_angle_3d(self) -> None:
        a = Keypoint(x=0.0, y=0.0, z=1.0)
        b = Keypoint(x=0.0, y=0.0, z=0.0)
        c = Keypoint(x=0.0, y=1.0, z=0.0)
        self.assertAlmostEqual(calculate_angle(a, b, c, use_3d=True), 90.0, places=5)

    def test_zero_length_segment_raises(self) -> None:
        a = Keypoint(x=1.0, y=1.0)
        b = Keypoint(x=1.0, y=1.0)
        c = Keypoint(x=2.0, y=1.0)
        with self.assertRaises(ValueError):
            calculate_angle(a, b, c)

    def test_bilateral_asymmetry(self) -> None:
        self.assertAlmostEqual(bilateral_asymmetry(92.5, 100.0) or 0.0, 7.5)
        self.assertIsNone(bilateral_asymmetry(None, 90.0))
        self.assertIsNone(bilateral_asymmetry(90.0, None))

    def test_angle_smoother_ema(self) -> None:
        smoother = AngleSmoother(alpha=0.5)
        self.assertEqual(smoother.update("left_knee", 100.0), 100.0)
        self.assertTrue(math.isclose(smoother.update("left_knee", 120.0), 110.0))
        smoother.reset()
        self.assertEqual(smoother.update("left_knee", 80.0), 80.0)

    def test_angle_smoother_invalid_alpha(self) -> None:
        with self.assertRaises(ValueError):
            AngleSmoother(alpha=0.0)
        with self.assertRaises(ValueError):
            AngleSmoother(alpha=1.5)


if __name__ == "__main__":
    unittest.main()
