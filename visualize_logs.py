from __future__ import annotations

import argparse
import csv
import html
import json
import math
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
except ModuleNotFoundError:
    plt = None  # type: ignore[assignment]

from chaos_engine import (
    ACTIONS,
    ATTACK_TYPES,
    DEFAULT_TRAFFIC_CONFIG_PATH,
    TRAFFIC_MODES,
    TRAFFIC_WINDOWS,
    TrafficProfile,
)


TIMESTAMP_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
DEFAULT_VISUAL_OUTPUT_DIR = Path(__file__).with_name("output") / "visuals"
AUTO_TRAFFIC_MODE = "auto"


def require_matplotlib() -> None:
    if plt is None:
        raise RuntimeError(
            "matplotlib is required for visual reports. Install db_sim requirements first."
        )


def read_log_rows(input_path: str | Path) -> List[Dict[str, str]]:
    path = Path(input_path)
    if not path.exists():
        raise FileNotFoundError(f"Log export not found: {path}")

    if path.suffix.lower() == ".jsonl":
        rows = [
            json.loads(line)
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
    else:
        with path.open("r", newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))

    for row in rows:
        if "attack_type" not in row or row["attack_type"] in {None, ""}:
            row["attack_type"] = "legacy_attack" if row.get("event_id", "").startswith("ATK-") else "benign"

    return rows


def parse_timestamp(value: str) -> datetime:
    return datetime.strptime(value, TIMESTAMP_FORMAT)


def elapsed_minutes(row: Dict[str, str], start: datetime) -> float:
    return (parse_timestamp(row["timestamp"]) - start).total_seconds() / 60.0


def bin_index(minutes: float, bin_minutes: int) -> int:
    return max(0, int(minutes // bin_minutes))


def adjacent_summary_path(input_path: str | Path) -> Path:
    return Path(input_path).with_suffix(".summary.json")


def read_run_metadata(input_path: str | Path) -> Dict[str, Any]:
    summary_path = adjacent_summary_path(input_path)
    if not summary_path.exists():
        return {}
    try:
        payload = json.loads(summary_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    if not isinstance(payload, dict):
        return {}
    return payload


def choose_bin_minutes(span_minutes: float, requested_bin_minutes: Optional[int]) -> int:
    if requested_bin_minutes is not None:
        if requested_bin_minutes <= 0:
            raise ValueError("bin_minutes must be greater than 0")
        return requested_bin_minutes
    if span_minutes <= 60:
        return 5
    if span_minutes <= 180:
        return 10
    if span_minutes <= 720:
        return 30
    return 60


def time_axis_bounds(max_elapsed_minutes: float, bin_minutes: Optional[int] = None) -> Tuple[float, float]:
    if bin_minutes is not None:
        bin_count = max(1, int(max_elapsed_minutes // bin_minutes) + 1)
        right = float(bin_count * bin_minutes)
    else:
        right = max(1.0, max_elapsed_minutes)
    return (0.0, right)


def apply_time_axis_bounds(ax: Any, max_elapsed_minutes: float, bin_minutes: Optional[int] = None) -> None:
    left, right = time_axis_bounds(max_elapsed_minutes, bin_minutes)
    ax.set_xlim(left, right)


def resolve_traffic_context(
    input_path: str | Path,
    traffic_mode: str = AUTO_TRAFFIC_MODE,
    traffic_window: Optional[str] = None,
    traffic_config_path: Optional[str | Path] = None,
) -> Dict[str, Any]:
    metadata = read_run_metadata(input_path)
    if traffic_mode != AUTO_TRAFFIC_MODE and traffic_mode not in TRAFFIC_MODES:
        raise ValueError(f"traffic_mode must be 'auto' or one of {TRAFFIC_MODES}")

    resolved_mode = traffic_mode
    if resolved_mode == AUTO_TRAFFIC_MODE:
        resolved_mode = str(metadata.get("traffic_mode") or "gaussian")
        if resolved_mode not in TRAFFIC_MODES:
            resolved_mode = "gaussian"

    resolved_window = traffic_window or str(metadata.get("traffic_window") or "workday")
    if resolved_window not in TRAFFIC_WINDOWS:
        resolved_window = "workday"

    profile: Optional[TrafficProfile] = None
    profile_source: Optional[str] = None
    if resolved_mode != "legacy":
        if traffic_config_path is not None:
            profile = TrafficProfile.from_path(
                traffic_config_path,
                traffic_window=resolved_window,
            )
        else:
            effective_profile = metadata.get("effective_traffic_profile")
            if isinstance(effective_profile, dict):
                profile = TrafficProfile.from_mapping(
                    effective_profile,
                    source=str(metadata.get("traffic_profile_source") or "summary metadata"),
                    traffic_window=resolved_window,
                )
            elif resolved_mode == "flat":
                profile = TrafficProfile.flat(traffic_window=resolved_window)
            else:
                profile = TrafficProfile.from_path(
                    DEFAULT_TRAFFIC_CONFIG_PATH,
                    traffic_window=resolved_window,
                )
        profile_source = profile.source

    return {
        "traffic_mode": resolved_mode,
        "traffic_window": resolved_window,
        "traffic_profile_source": profile_source,
        "profile": profile,
        "run_metadata": metadata,
        "summary_metadata_path": str(adjacent_summary_path(input_path))
        if adjacent_summary_path(input_path).exists()
        else None,
    }


def save_expected_rate_curve(profile: TrafficProfile, output_path: Path) -> None:
    require_matplotlib()
    minutes = list(range(0, int(profile.active_minutes) + 1))
    baseline = [profile.baseline_rate_per_minute for _ in minutes]
    morning = [
        profile.morning_peak.amplitude_rate_per_minute
        * math.exp(
            -((minute - profile.morning_center_minutes) ** 2)
            / (2.0 * profile.morning_peak.sigma_minutes**2)
        )
        for minute in minutes
    ]
    afternoon = [
        profile.afternoon_peak.amplitude_rate_per_minute
        * math.exp(
            -((minute - profile.afternoon_center_minutes) ** 2)
            / (2.0 * profile.afternoon_peak.sigma_minutes**2)
        )
        for minute in minutes
    ]
    total = [baseline[idx] + morning[idx] + afternoon[idx] for idx in range(len(minutes))]

    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(minutes, total, label="total", linewidth=2.5, color="#1f77b4")
    ax.plot(minutes, baseline, label="baseline", linestyle="--", color="#555555")
    ax.plot(minutes, morning, label="morning peak", color="#2ca02c")
    ax.plot(minutes, afternoon, label="afternoon peak", color="#ff7f0e")
    ax.axvline(profile.lunch_time_minutes, color="#777777", linestyle=":", label="lunch")
    ax.set_title("Expected benign session arrival rate")
    ax.set_xlabel("Minutes since cycle start")
    ax.set_ylabel("Sessions per minute")
    apply_time_axis_bounds(ax, profile.active_minutes)
    ax.grid(alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)


def save_observed_arrivals(
    rows: List[Dict[str, str]],
    profile: Optional[TrafficProfile],
    start: datetime,
    bin_minutes: int,
    output_path: Path,
    title: str = "Observed benign session arrivals vs expected rate",
) -> None:
    benign_logins = [
        row
        for row in rows
        if row.get("attack_type") == "benign" and row.get("action") == "login"
    ]
    max_elapsed = max(elapsed_minutes(row, start) for row in rows)
    max_bin = max(1, bin_index(max_elapsed, bin_minutes))
    bins = list(range(max_bin + 1))
    observed = [0 for _ in bins]

    for row in benign_logins:
        observed[bin_index(elapsed_minutes(row, start), bin_minutes)] += 1

    x_values = [idx * bin_minutes for idx in bins]
    x_centers = [value + (bin_minutes / 2.0) for value in x_values]

    fig, ax = plt.subplots(figsize=(11, 5))
    ax.bar(
        x_values,
        observed,
        width=bin_minutes,
        align="edge",
        label="observed benign logins",
        color="#4c78a8",
    )
    if profile is not None:
        expected = [
            profile.rate_at_minute(center) * bin_minutes
            for center in x_centers
        ]
        ax.plot(x_centers, expected, label="expected arrivals", color="#f58518", linewidth=2.5)
    ax.set_title(title)
    ax.set_xlabel("Minutes since first log row")
    ax.set_ylabel(f"Sessions per {bin_minutes} minutes")
    apply_time_axis_bounds(ax, max_elapsed, bin_minutes)
    ax.grid(axis="y", alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)


def save_legacy_expected_reference(
    rows: List[Dict[str, str]],
    start: datetime,
    bin_minutes: int,
    output_path: Path,
) -> None:
    save_observed_arrivals(
        rows=rows,
        profile=None,
        start=start,
        bin_minutes=bin_minutes,
        output_path=output_path,
        title="Legacy traffic observed session arrivals",
    )


def save_event_volume(
    rows: List[Dict[str, str]], start: datetime, bin_minutes: int, output_path: Path
) -> None:
    max_elapsed = max(elapsed_minutes(row, start) for row in rows)
    max_bin = max(1, bin_index(max_elapsed, bin_minutes))
    bins = list(range(max_bin + 1))
    benign = [0 for _ in bins]
    attacks = [0 for _ in bins]

    for row in rows:
        target = attacks if row.get("attack_type") != "benign" else benign
        target[bin_index(elapsed_minutes(row, start), bin_minutes)] += 1

    x_values = [idx * bin_minutes for idx in bins]
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.bar(
        x_values,
        benign,
        width=bin_minutes,
        align="edge",
        label="benign",
        color="#59a14f",
    )
    ax.bar(
        x_values,
        attacks,
        width=bin_minutes,
        align="edge",
        bottom=benign,
        label="attack",
        color="#e15759",
    )
    ax.set_title("Total event volume")
    ax.set_xlabel("Minutes since first log row")
    ax.set_ylabel(f"Rows per {bin_minutes} minutes")
    apply_time_axis_bounds(ax, max_elapsed, bin_minutes)
    ax.grid(axis="y", alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)


def save_attack_timeline(rows: List[Dict[str, str]], start: datetime, output_path: Path) -> None:
    attack_rows = [row for row in rows if row.get("attack_type") != "benign"]
    labels = sorted({row["attack_type"] for row in attack_rows})

    fig, ax = plt.subplots(figsize=(11, 4.8))
    if not attack_rows:
        ax.text(0.5, 0.5, "No attack rows found", ha="center", va="center", transform=ax.transAxes)
        ax.set_axis_off()
    else:
        y_positions = {label: idx for idx, label in enumerate(labels)}
        x_values = [elapsed_minutes(row, start) for row in attack_rows]
        y_values = [y_positions[row["attack_type"]] for row in attack_rows]
        colors = ["#e15759" if row["event_id"].startswith("ATK-") else "#9c755f" for row in attack_rows]
        ax.scatter(x_values, y_values, c=colors, alpha=0.8, s=28)
        ax.set_yticks(list(y_positions.values()), labels)
        ax.set_xlabel("Minutes since first log row")
        ax.set_title("Attack timeline by attack_type")
        apply_time_axis_bounds(ax, max(x_values))
        ax.grid(axis="x", alpha=0.25)

    fig.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)


def save_action_mix(
    rows: List[Dict[str, str]], start: datetime, bin_minutes: int, output_path: Path
) -> None:
    max_elapsed = max(elapsed_minutes(row, start) for row in rows)
    max_bin = max(1, bin_index(max_elapsed, bin_minutes))
    bins = list(range(max_bin + 1))
    counts = {action: [0 for _ in bins] for action in ACTIONS}

    for row in rows:
        action = row.get("action")
        if action in counts:
            counts[action][bin_index(elapsed_minutes(row, start), bin_minutes)] += 1

    x_values = [idx * bin_minutes for idx in bins]
    bottoms = [0 for _ in bins]
    colors = [
        "#4e79a7",
        "#f28e2b",
        "#e15759",
        "#76b7b2",
        "#59a14f",
        "#edc948",
        "#b07aa1",
        "#ff9da7",
    ]

    fig, ax = plt.subplots(figsize=(11, 5.5))
    for idx, action in enumerate(ACTIONS):
        values = counts[action]
        ax.bar(
            x_values,
            values,
            width=bin_minutes,
            align="edge",
            bottom=bottoms,
            label=action,
            color=colors[idx % len(colors)],
        )
        bottoms = [bottoms[pos] + values[pos] for pos in range(len(bins))]

    ax.set_title("Action mix over time")
    ax.set_xlabel("Minutes since first log row")
    ax.set_ylabel(f"Rows per {bin_minutes} minutes")
    apply_time_axis_bounds(ax, max_elapsed, bin_minutes)
    ax.grid(axis="y", alpha=0.25)
    ax.legend(ncol=4, fontsize=8)
    fig.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)


def save_attack_counts(rows: List[Dict[str, str]], output_path: Path) -> None:
    counts = Counter(row.get("attack_type", "missing") for row in rows if row.get("attack_type") != "benign")
    labels = [attack for attack in ATTACK_TYPES if counts.get(attack, 0) > 0]
    labels.extend(sorted(label for label in counts if label not in labels))
    values = [counts[label] for label in labels]

    fig, ax = plt.subplots(figsize=(8, 4.5))
    if values:
        ax.bar(labels, values, color="#e15759")
        ax.tick_params(axis="x", labelrotation=20)
        ax.set_ylabel("Rows")
    else:
        ax.text(0.5, 0.5, "No attack rows found", ha="center", va="center", transform=ax.transAxes)
        ax.set_axis_off()
    ax.set_title("Attack row counts")
    fig.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)


def build_summary(rows: List[Dict[str, str]], start: datetime, bin_minutes: int) -> Dict[str, Any]:
    end = max(parse_timestamp(row["timestamp"]) for row in rows)
    attack_counts = Counter(row.get("attack_type", "missing") for row in rows)
    action_counts = Counter(row.get("action", "missing") for row in rows)
    return {
        "total_rows": len(rows),
        "first_timestamp": start.strftime(TIMESTAMP_FORMAT),
        "last_timestamp": end.strftime(TIMESTAMP_FORMAT),
        "span_minutes": round((end - start).total_seconds() / 60.0, 2),
        "bin_minutes": bin_minutes,
        "benign_rows": attack_counts.get("benign", 0),
        "attack_rows": len(rows) - attack_counts.get("benign", 0),
        "attack_type_counts": dict(attack_counts),
        "top_actions": dict(action_counts.most_common(8)),
    }


def write_html_report(
    report_path: Path,
    input_path: Path,
    summary: Dict[str, Any],
    chart_paths: List[Path],
) -> None:
    summary_rows = "\n".join(
        f"<tr><th>{html.escape(str(key))}</th><td>{html.escape(str(value))}</td></tr>"
        for key, value in summary.items()
    )
    chart_markup = "\n".join(
        f'<section><h2>{html.escape(path.stem.replace("_", " ").title())}</h2>'
        f'<img src="{html.escape(path.name)}" alt="{html.escape(path.stem)}"></section>'
        for path in chart_paths
    )
    report_path.write_text(
        f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Chaos Log Visual Report</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 32px; color: #222; }}
    h1 {{ margin-bottom: 4px; }}
    .source {{ color: #555; margin-top: 0; }}
    table {{ border-collapse: collapse; margin: 24px 0; min-width: 520px; }}
    th, td {{ border: 1px solid #ddd; padding: 8px 10px; text-align: left; }}
    th {{ background: #f5f5f5; }}
    section {{ margin: 32px 0; }}
    img {{ max-width: 100%; border: 1px solid #ddd; }}
  </style>
</head>
<body>
  <h1>Chaos Log Visual Report</h1>
  <p class="source">Input: {html.escape(str(input_path))}</p>
  <table>
    {summary_rows}
  </table>
  {chart_markup}
</body>
</html>
""",
        encoding="utf-8",
    )


def build_report(
    input_path: str | Path,
    output_dir: str | Path = DEFAULT_VISUAL_OUTPUT_DIR,
    traffic_config_path: Optional[str | Path] = None,
    bin_minutes: Optional[int] = None,
    traffic_mode: str = AUTO_TRAFFIC_MODE,
    traffic_window: Optional[str] = None,
    archive_output: bool = False,
) -> Dict[str, Any]:
    input_file = Path(input_path)
    output_root = Path(output_dir)
    output_root.mkdir(parents=True, exist_ok=True)

    rows = read_log_rows(input_file)
    if not rows:
        raise ValueError(f"No rows found in {input_file}")

    rows.sort(key=lambda row: row["timestamp"])
    start = parse_timestamp(rows[0]["timestamp"])
    max_elapsed = max(elapsed_minutes(row, start) for row in rows)
    effective_bin_minutes = choose_bin_minutes(max_elapsed, bin_minutes)
    traffic_context = resolve_traffic_context(
        input_file,
        traffic_mode=traffic_mode,
        traffic_window=traffic_window,
        traffic_config_path=traffic_config_path,
    )
    profile = traffic_context["profile"]
    prefix = input_file.stem if archive_output else "latest"

    chart_paths = [
        output_root / f"{prefix}_expected_rate.png",
        output_root / f"{prefix}_observed_arrivals.png",
        output_root / f"{prefix}_event_volume.png",
        output_root / f"{prefix}_attack_timeline.png",
        output_root / f"{prefix}_action_mix.png",
        output_root / f"{prefix}_attack_counts.png",
    ]

    if traffic_context["traffic_mode"] == "legacy":
        save_legacy_expected_reference(rows, start, effective_bin_minutes, chart_paths[0])
        expected_chart_source = "legacy_observed_reference"
    else:
        if profile is None:
            raise RuntimeError("profile-based visual report requires a traffic profile")
        save_expected_rate_curve(profile, chart_paths[0])
        expected_chart_source = "traffic_profile"

    save_observed_arrivals(
        rows,
        profile,
        start,
        effective_bin_minutes,
        chart_paths[1],
        title=(
            "Observed benign session arrivals"
            if profile is None
            else "Observed benign session arrivals vs expected rate"
        ),
    )
    save_event_volume(rows, start, effective_bin_minutes, chart_paths[2])
    save_attack_timeline(rows, start, chart_paths[3])
    save_action_mix(rows, start, effective_bin_minutes, chart_paths[4])
    save_attack_counts(rows, chart_paths[5])

    summary = build_summary(rows, start, effective_bin_minutes)
    run_metadata = traffic_context["run_metadata"]
    summary.update(
        {
            "traffic_mode": traffic_context["traffic_mode"],
            "traffic_window": traffic_context["traffic_window"],
            "traffic_profile_source": traffic_context["traffic_profile_source"],
            "summary_metadata_path": traffic_context["summary_metadata_path"],
            "expected_rate_chart": expected_chart_source,
            "attack_counts_requested": run_metadata.get("attack_counts_requested"),
            "attack_campaigns_started": run_metadata.get("attack_campaigns_started"),
        }
    )
    report_path = output_root / f"{prefix}_visual_report.html"
    write_html_report(report_path, input_file, summary, chart_paths)

    return {
        "report": str(report_path),
        "charts": [str(path) for path in chart_paths],
        "summary": summary,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Create visual verification charts from a Chaos Engine export")
    parser.add_argument("--input", required=True, help="CSV or JSONL log export to visualize")
    parser.add_argument(
        "--traffic-config",
        default=None,
        help="Traffic profile JSON used for profile-based expected-rate curves",
    )
    parser.add_argument(
        "--traffic-mode",
        choices=(AUTO_TRAFFIC_MODE, *TRAFFIC_MODES),
        default=AUTO_TRAFFIC_MODE,
        help="Traffic mode for the expected-rate chart; auto reads adjacent summary metadata",
    )
    parser.add_argument(
        "--traffic-window",
        choices=TRAFFIC_WINDOWS,
        default=None,
        help="Override traffic window for profile-based expected-rate curves",
    )
    parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_VISUAL_OUTPUT_DIR),
        help="Directory for the HTML report and PNG charts",
    )
    parser.add_argument(
        "--bin-minutes",
        type=int,
        default=None,
        help="Aggregation bin size; omit to auto-select based on run span",
    )
    parser.add_argument(
        "--archive-output",
        action="store_true",
        help="Write input-stem report/chart filenames instead of overwriting latest_*",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    result = build_report(
        input_path=args.input,
        output_dir=args.output_dir,
        traffic_config_path=args.traffic_config,
        bin_minutes=args.bin_minutes,
        traffic_mode=args.traffic_mode,
        traffic_window=args.traffic_window,
        archive_output=args.archive_output,
    )
    print(f"Visual report: {result['report']}")
    for chart in result["charts"]:
        print(f"Chart: {chart}")


if __name__ == "__main__":
    main()
