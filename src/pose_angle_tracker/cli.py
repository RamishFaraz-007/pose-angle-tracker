"""Command-line interface for pose-angle-tracker."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Optional, Sequence

from .evaluator import ExerciseSessionEvaluator
from .io_utils import export_csv, export_json, load_session_json, render_markdown_report
from .rules import EXERCISE_RULES, get_exercise_rule


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pose-angle-tracker",
        description="Analyze BlazePose-compatible keypoint streams for joint angles, reps, and posture feedback.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list-exercises", help="List supported exercises and their angle rules.")

    analyze = sub.add_parser("analyze", help="Analyze a recorded JSON keypoint session.")
    analyze.add_argument("input", type=Path, help="Path to session JSON file.")
    analyze.add_argument(
        "--exercise",
        default="squat",
        help="Exercise rule key (default: squat).",
    )
    analyze.add_argument(
        "--alpha",
        type=float,
        default=0.4,
        help="EMA smoothing factor in (0, 1] (default: 0.4).",
    )
    analyze.add_argument(
        "--min-visibility",
        type=float,
        default=0.5,
        help="Minimum keypoint visibility threshold (default: 0.5).",
    )
    analyze.add_argument(
        "--use-3d",
        action="store_true",
        help="Include z coordinates when calculating joint angles.",
    )
    analyze.add_argument(
        "--format",
        choices=("text", "json", "markdown"),
        default="text",
        help="Stdout report format (default: text).",
    )
    analyze.add_argument("--csv-out", type=Path, help="Optional CSV output path for per-frame metrics.")
    analyze.add_argument("--json-out", type=Path, help="Optional JSON output path for session summary.")
    analyze.add_argument("--md-out", type=Path, help="Optional Markdown report output path.")
    return parser


def _render_text(summary: dict[str, object]) -> str:
    lines = [
        f"=== {summary['display_name']} ({summary['exercise']}) ===",
        f"Frames Analyzed : {summary['total_frames']}",
        f"Duration        : {summary['duration_s']} s",
        f"Completed Reps  : {summary['completed_reps']}",
        f"Warning Frames  : {summary['warning_frames']}",
        f"Critical Frames : {summary['critical_frames']}",
        f"Max Asymmetry   : {summary['max_asymmetry_deg']} deg"
        if summary["max_asymmetry_deg"] is not None
        else "Max Asymmetry   : N/A",
    ]
    cues = summary.get("cue_counts", {})
    if isinstance(cues, dict) and cues:
        lines.append("Triggered Cues  : " + ", ".join(f"{k} ({v})" for k, v in sorted(cues.items())))
    return "\n".join(lines)


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entry point returning process exit code."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "list-exercises":
        for key, rule in sorted(EXERCISE_RULES.items()):
            print(f"{key:16s} - {rule.display_name}: {rule.description}")
        return 0

    rule = get_exercise_rule(args.exercise)
    frames = load_session_json(args.input)
    evaluator = ExerciseSessionEvaluator(
        rule,
        min_visibility=args.min_visibility,
        smoothing_alpha=args.alpha,
        use_3d=args.use_3d,
    )
    report = evaluator.evaluate_session(frames)

    if args.csv_out:
        export_csv(report, args.csv_out)
    if args.json_out:
        export_json(report, args.json_out)
    if args.md_out:
        args.md_out.parent.mkdir(parents=True, exist_ok=True)
        args.md_out.write_text(render_markdown_report(report), encoding="utf-8")

    if args.format == "json":
        print(json.dumps(report.to_summary_dict(), indent=2))
    elif args.format == "markdown":
        print(render_markdown_report(report))
    else:
        print(_render_text(report.to_summary_dict()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
