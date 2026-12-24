from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict

from chaos_engine import DEFAULT_TRAFFIC_CONFIG_PATH, TrafficProfile


DEFAULT_LAB_OUTPUT_PATH = Path(__file__).with_name("output") / "visuals" / "traffic_profile_lab.html"


def load_profile_config(path: str | Path) -> Dict[str, Any]:
    profile_path = Path(path)
    payload = json.loads(profile_path.read_text(encoding="utf-8"))
    TrafficProfile.from_mapping(payload, source=str(profile_path))
    return payload


def build_lab_html(config: Dict[str, Any]) -> str:
    config_json = json.dumps(config, separators=(",", ":"))
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Chaos Traffic Profile Lab</title>
  <style>
    body {{
      font-family: Arial, sans-serif;
      margin: 28px;
      color: #222;
      background: #fafafa;
    }}
    main {{
      max-width: 1180px;
      margin: 0 auto;
    }}
    h1 {{
      margin-bottom: 4px;
    }}
    .subtitle {{
      margin-top: 0;
      color: #555;
    }}
    .workspace {{
      display: grid;
      grid-template-columns: minmax(260px, 340px) 1fr;
      gap: 24px;
      align-items: start;
    }}
    .controls {{
      background: #fff;
      border: 1px solid #ddd;
      padding: 16px;
    }}
    .control {{
      margin-bottom: 14px;
    }}
    label {{
      display: flex;
      justify-content: space-between;
      gap: 12px;
      font-size: 14px;
      font-weight: 700;
    }}
    input[type="range"] {{
      width: 100%;
      margin-top: 8px;
    }}
    canvas {{
      width: 100%;
      min-height: 520px;
      background: #fff;
      border: 1px solid #ddd;
    }}
    .legend {{
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      margin-top: 12px;
      font-size: 14px;
    }}
    .swatch {{
      display: inline-block;
      width: 12px;
      height: 12px;
      margin-right: 6px;
      vertical-align: -1px;
    }}
    @media (max-width: 860px) {{
      .workspace {{
        grid-template-columns: 1fr;
      }}
    }}
  </style>
</head>
<body>
<main>
  <h1>Chaos Traffic Profile Lab</h1>
  <p class="subtitle">Tune the Gaussian traffic profile and watch the expected arrival-rate curve update.</p>
  <div class="workspace">
    <section class="controls" id="controls"></section>
    <section>
      <canvas id="curve" width="960" height="560"></canvas>
      <div class="legend">
        <span><span class="swatch" style="background:#4e79a7"></span>Total</span>
        <span><span class="swatch" style="background:#777"></span>Baseline</span>
        <span><span class="swatch" style="background:#59a14f"></span>Morning peak</span>
        <span><span class="swatch" style="background:#f28e2b"></span>Afternoon peak</span>
        <span><span class="swatch" style="background:#e15759"></span>Lunch</span>
      </div>
    </section>
  </div>
</main>
<script>
const initialConfig = {config_json};
const controls = [
  ["workday_minutes", "Workday minutes", 60, 1440, 10, initialConfig.workday_minutes],
  ["lunch_time_minutes", "Lunch time", 0, initialConfig.workday_minutes, 5, initialConfig.lunch_time_minutes],
  ["baseline_rate_per_minute", "Baseline rate", 0, 2, 0.01, initialConfig.baseline_rate_per_minute],
  ["morning_distance", "Morning distance", 0, 360, 5, initialConfig.morning_peak.distance_from_lunch_minutes],
  ["morning_sigma", "Morning sigma", 5, 240, 5, initialConfig.morning_peak.sigma_minutes],
  ["morning_amplitude", "Morning amplitude", 0, 2, 0.01, initialConfig.morning_peak.amplitude_rate_per_minute],
  ["afternoon_distance", "Afternoon distance", 0, 360, 5, initialConfig.afternoon_peak.distance_from_lunch_minutes],
  ["afternoon_sigma", "Afternoon sigma", 5, 240, 5, initialConfig.afternoon_peak.sigma_minutes],
  ["afternoon_amplitude", "Afternoon amplitude", 0, 2, 0.01, initialConfig.afternoon_peak.amplitude_rate_per_minute]
];
const values = Object.fromEntries(controls.map(control => [control[0], Number(control[5])]));

function formatValue(value) {{
  return Number(value).toFixed(value < 3 ? 2 : 0);
}}

function buildControls() {{
  const root = document.getElementById("controls");
  controls.forEach(([id, label, min, max, step]) => {{
    const wrapper = document.createElement("div");
    wrapper.className = "control";
    const labelEl = document.createElement("label");
    labelEl.htmlFor = id;
    const text = document.createElement("span");
    text.textContent = label;
    const number = document.createElement("span");
    number.id = `${{id}}_value`;
    number.textContent = formatValue(values[id]);
    const input = document.createElement("input");
    input.type = "range";
    input.id = id;
    input.min = min;
    input.max = max;
    input.step = step;
    input.value = values[id];
    input.addEventListener("input", () => {{
      values[id] = Number(input.value);
      if (id === "workday_minutes") {{
        const lunch = document.getElementById("lunch_time_minutes");
        lunch.max = values[id];
        values.lunch_time_minutes = Math.min(values.lunch_time_minutes, values[id]);
        lunch.value = values.lunch_time_minutes;
        document.getElementById("lunch_time_minutes_value").textContent = formatValue(values.lunch_time_minutes);
      }}
      number.textContent = formatValue(values[id]);
      draw();
    }});
    labelEl.appendChild(text);
    labelEl.appendChild(number);
    wrapper.appendChild(labelEl);
    wrapper.appendChild(input);
    root.appendChild(wrapper);
  }});
}}

function gaussian(t, center, sigma, amplitude) {{
  return amplitude * Math.exp(-Math.pow(t - center, 2) / (2 * Math.pow(sigma, 2)));
}}

function ratesAt(t) {{
  const morningCenter = values.lunch_time_minutes - values.morning_distance;
  const afternoonCenter = values.lunch_time_minutes + values.afternoon_distance;
  const baseline = values.baseline_rate_per_minute;
  const morning = gaussian(t, morningCenter, values.morning_sigma, values.morning_amplitude);
  const afternoon = gaussian(t, afternoonCenter, values.afternoon_sigma, values.afternoon_amplitude);
  return {{ baseline, morning, afternoon, total: baseline + morning + afternoon }};
}}

function drawLine(ctx, points, color, plot, width = 2) {{
  ctx.beginPath();
  points.forEach((point, idx) => {{
    const x = plot.left + (point.t / values.workday_minutes) * plot.width;
    const y = plot.top + plot.height - (point.value / plot.maxRate) * plot.height;
    if (idx === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  }});
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.stroke();
}}

function draw() {{
  const canvas = document.getElementById("curve");
  const ctx = canvas.getContext("2d");
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  const plot = {{ left: 64, top: 34, width: canvas.width - 96, height: canvas.height - 96, maxRate: 1 }};
  const points = [];
  for (let t = 0; t <= values.workday_minutes; t += 2) {{
    const rates = ratesAt(t);
    points.push({{ t, ...rates }});
    plot.maxRate = Math.max(plot.maxRate, rates.total * 1.1);
  }}

  ctx.strokeStyle = "#ddd";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(plot.left, plot.top);
  ctx.lineTo(plot.left, plot.top + plot.height);
  ctx.lineTo(plot.left + plot.width, plot.top + plot.height);
  ctx.stroke();

  for (let tick = 0; tick <= values.workday_minutes; tick += 60) {{
    const x = plot.left + (tick / values.workday_minutes) * plot.width;
    ctx.strokeStyle = "#eee";
    ctx.beginPath();
    ctx.moveTo(x, plot.top);
    ctx.lineTo(x, plot.top + plot.height);
    ctx.stroke();
    ctx.fillStyle = "#555";
    ctx.font = "12px Arial";
    ctx.fillText(String(tick), x - 10, plot.top + plot.height + 22);
  }}

  const lunchX = plot.left + (values.lunch_time_minutes / values.workday_minutes) * plot.width;
  ctx.strokeStyle = "#e15759";
  ctx.setLineDash([5, 5]);
  ctx.beginPath();
  ctx.moveTo(lunchX, plot.top);
  ctx.lineTo(lunchX, plot.top + plot.height);
  ctx.stroke();
  ctx.setLineDash([]);

  drawLine(ctx, points.map(point => ({{ t: point.t, value: point.baseline }})), "#777", plot, 1.5);
  drawLine(ctx, points.map(point => ({{ t: point.t, value: point.morning }})), "#59a14f", plot, 2);
  drawLine(ctx, points.map(point => ({{ t: point.t, value: point.afternoon }})), "#f28e2b", plot, 2);
  drawLine(ctx, points.map(point => ({{ t: point.t, value: point.total }})), "#4e79a7", plot, 3);

  ctx.fillStyle = "#222";
  ctx.font = "14px Arial";
  ctx.fillText("minutes", plot.left + plot.width - 42, plot.top + plot.height + 44);
  ctx.save();
  ctx.translate(18, plot.top + 150);
  ctx.rotate(-Math.PI / 2);
  ctx.fillText("sessions per minute", 0, 0);
  ctx.restore();
}}

buildControls();
draw();
</script>
</body>
</html>
"""


def build_lab(
    traffic_config_path: str | Path = DEFAULT_TRAFFIC_CONFIG_PATH,
    output_path: str | Path = DEFAULT_LAB_OUTPUT_PATH,
) -> str:
    config = load_profile_config(traffic_config_path)
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(build_lab_html(config), encoding="utf-8")
    return str(target)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate a self-contained traffic profile tuning lab")
    parser.add_argument(
        "--traffic-config",
        default=str(DEFAULT_TRAFFIC_CONFIG_PATH),
        help="Traffic profile JSON to use as initial slider values",
    )
    parser.add_argument(
        "--output",
        default=str(DEFAULT_LAB_OUTPUT_PATH),
        help="HTML output path",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    output = build_lab(args.traffic_config, args.output)
    print(f"Traffic profile lab: {output}")


if __name__ == "__main__":
    main()
