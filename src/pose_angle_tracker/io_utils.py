"""JSON loading and CSV/Markdown report exporters."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import List

from .evaluator import SessionReport
from .landmarks import PoseFrame


def load_session_json(path: Path) -> List[PoseFrame]:
    """Load a list of PoseFrames from a JSON session file."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and "frames" in data:
        raw_frames = data["frames"]
    elif isinstance(data, list):
        raw_frames = data
    else:
        raise ValueError("JSON session must be a list of frames or an object with a 'frames' key.")
    return [PoseFrame.from_dict(frame) for frame in raw_frames]


def export_csv(report: SessionReport, path: Path) -> None:
    """Export per-frame joint angles, phase, rep count, and alerts to CSV."""
    joint_names = sorted(report.angle_summary.keys())
    fieldnames = [
        "timestamp_s",
        "phase",
        "rep_count",
        "asymmetry_deg",
        *joint_names,
        "feedback_checks",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for frame in report.frames:
            row = {
                "timestamp_s": f"{frame.timestamp_s:.3f}",
                "phase": frame.phase,
                "rep_count": frame.rep_count,
                "asymmetry_deg": "" if frame.asymmetry_deg is None else f"{frame.asymmetry_deg:.2f}",
                "feedback_checks": ";".join(fb.check for fb in frame.feedback),
            }
            for joint in joint_names:
                val = frame.angles_deg.get(joint)
                row[joint] = "" if val is None else f"{val:.2f}"
            writer.writerow(row)


def render_markdown_report(report: SessionReport) -> str:
    """Render a clean Markdown summary of a SessionReport."""
    lines = [
        f"# Session Report — {report.display_name}",
        "",
        "| Metric | Value |",
        "| :--- | :--- |",
        f"| Exercise | `{report.exercise}` |",
        f"| Frames Analyzed | {report.total_frames} |",
        f"| Duration | {report.duration_s:.2f} s |",
        f"| Completed Reps | **{report.completed_reps}** |",
        f"| Warning Frames | {report.warning_frames} |",
        f"| Critical Frames | {report.critical_frames} |",
        f"| Max Bilateral Asymmetry | "
        f"{f'{report.max_asymmetry_deg:.1f}°' if report.max_asymmetry_deg is not None else 'N/A'} |",
        "",
        "## Joint Angle Summary",
        "",
        "| Joint | Min (°) | Max (°) | Avg (°) |",
        "| :--- | ---: | ---: | ---: |",
    ]
    for joint, stats in sorted(report.angle_summary.items()):
        lines.append(
            f"| `{joint}` | {stats['min_deg']:.1f} | {stats['max_deg']:.1f} | {stats['avg_deg']:.1f} |"
        )

    if report.cue_counts:
        lines.extend(
            [
                "",
                "## Form Feedback Triggered",
                "",
                "| Check | Frame Count |",
                "| :--- | ---: |",
            ]
        )
        for check, count in sorted(report.cue_counts.items(), key=lambda kv: (-kv[1], kv[0])):
            lines.append(f"| `{check}` | {count} |")

    lines.append("")
    return "\n".join(lines)


def export_json(report: SessionReport, path: Path) -> None:
    """Write the summary dictionary of a SessionReport to JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report.to_summary_dict(), indent=2), encoding="utf-8")
