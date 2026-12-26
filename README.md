# Pose Angle Tracker

<div align="center">
  <img src="./assets/banner.jpg" width="100%" alt="Pose Angle Tracker — Edge AI Joint-Angle & Posture Engine" />
</div>

<p align="center">
  <a href="https://github.com/RamishFaraz-007/pose-angle-tracker/actions/workflows/ci.yml"><img src="https://github.com/RamishFaraz-007/pose-angle-tracker/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/Dependencies-Zero%20Required-0284c7?style=flat-square" alt="Zero Required Dependencies" />
  <img src="https://img.shields.io/badge/License-MIT-green?style=flat-square" alt="MIT License" />
</p>

A lightweight, **zero-dependency Python engine** for computing 2D/3D joint angles, smoothing pose jitter, evaluating posture safety thresholds, checking bilateral symmetry, and counting exercise repetitions from **MediaPipe BlazePose** keypoint streams.

Built as a modular software companion to the [**Smart Physiotherapy & Posture Correction System (FYP-I)**](https://github.com/RamishFaraz-007/Smart-Physiotherapy-Posture-Correction-System-FYP-1) — designed so the core biomechanics and feedback logic can run offline on **Raspberry Pi 5**, desktop Python, or CI pipelines without requiring a webcam or GPU.

---

## Features

- **2D & 3D Joint Angle Engine** — Clamped dot-product vector math (`calculate_angle`) with zero-length segment protection.
- **EMA Jitter Smoothing** — Per-joint Exponential Moving Average filter (`AngleSmoother`) to stabilize noisy frame-by-frame keypoints.
- **Hysteresis Rep Counter** — Stateful phase machine supporting both flexion-peak (`squat`, `bicep_curl`, `neck_posture`) and extension-peak (`shoulder_press`) movements.
- **Posture & Safety Cues** — Declarative rule definitions detecting forward torso lean, deep knee strain, elbow drift, forward-head posture, and bilateral asymmetry.
- **BlazePose 33-Landmark Support** — Full index map matching Google MediaPipe BlazePose with visibility filtering.
- **CLI & Multi-Format Export** — Analyze recorded keypoint JSON sessions and export **Text**, **JSON**, **CSV**, or **Markdown** reports.

---

## Architecture

```text
pose-angle-tracker/
├── src/pose_angle_tracker/
│   ├── landmarks.py   # BlazePose 33-landmark map & Keypoint/PoseFrame models
│   ├── geometry.py    # 2D/3D angle calculation, bilateral symmetry & EMA smoother
│   ├── rules.py       # Declarative exercise rules & posture safety thresholds
│   ├── evaluator.py   # Stateful rep counter, feedback engine & SessionReport
│   ├── io_utils.py    # JSON loader + CSV, JSON & Markdown report exporters
│   └── cli.py         # Argparse CLI (`pose-angle-tracker`)
├── examples/
│   └── sample_squat_session.json  # Synthetic 3-rep session with form warnings
├── tests/             # Unit & end-to-end CLI test suite (unittest / pytest)
└── .github/workflows/ci.yml       # Automated GitHub Actions CI (Python 3.11 & 3.12)
```

---

## Quick Start

```bash
git clone https://github.com/RamishFaraz-007/pose-angle-tracker.git
cd pose-angle-tracker
pip install -e .

# List supported exercise profiles
pose-angle-tracker list-exercises

# Analyze the included sample squat session
pose-angle-tracker analyze examples/sample_squat_session.json --exercise squat --alpha 1.0

# Export per-frame CSV + summary Markdown report
pose-angle-tracker analyze examples/sample_squat_session.json \
  --exercise squat \
  --csv-out output/session.csv \
  --md-out output/report.md
```

### Example Output

```text
=== Bodyweight Squat (squat) ===
Frames Analyzed : 17
Duration        : 3.2 s
Completed Reps  : 3
Warning Frames  : 2
Critical Frames : 0
Max Asymmetry   : 18.0 deg
Triggered Cues  : bilateral_asymmetry (2), torso_lean (1)
```

### Python API

```python
from pathlib import Path
from pose_angle_tracker import ExerciseSessionEvaluator, get_exercise_rule
from pose_angle_tracker.io_utils import load_session_json

frames = load_session_json(Path("examples/sample_squat_session.json"))
evaluator = ExerciseSessionEvaluator(get_exercise_rule("squat"), smoothing_alpha=0.4)
report = evaluator.evaluate_session(frames)

print(report.completed_reps, report.cue_counts)
```

---

## Supported Exercises

| Key | Exercise | Tracked Joints | Alerts Checked |
| :--- | :--- | :--- | :--- |
| `squat` | Bodyweight Squat | Left/Right Knee, Torso-Hip | Forward torso lean, deep knee strain, bilateral asymmetry |
| `bicep_curl` | Bicep Curl | Left/Right Elbow, Shoulder Swing | Elbow drift, bilateral asymmetry |
| `shoulder_press` | Overhead Shoulder Press | Left/Right Elbow | Low elbow drop, bilateral asymmetry |
| `neck_posture` | Seated Neck & Posture Check | Left/Right Ear-Shoulder-Hip | Forward-head posture, bilateral asymmetry |

---

## Running Tests

```bash
# Works with zero extra dependencies
python -m unittest discover -s tests -v

# Or with pytest (used in CI)
pip install -e ".[dev]"
pytest -v
```

---

## Optional Live Webcam Stack

```bash
pip install -e ".[webcam]"
```

Installs `opencv-python`, `mediapipe`, and `numpy` for wiring live MediaPipe BlazePose landmarks into `PoseFrame` objects in real time.

---

## Author

**Ramish Faraz** — BS Computer Engineering, Air University, Islamabad  
Related Project: [Smart-Physiotherapy-Posture-Correction-System-FYP-1](https://github.com/RamishFaraz-007/Smart-Physiotherapy-Posture-Correction-System-FYP-1)
