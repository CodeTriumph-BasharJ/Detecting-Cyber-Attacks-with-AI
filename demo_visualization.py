import argparse

from chaos_engine import ChaosEngine
from chaos_visualizer import ChaosVisualizer


def parse_args() -> argparse.Namespace:
  parser = argparse.ArgumentParser(
      description="Generate Chaos Engine data and create attack-type timeline visualizations."
  )
  parser.add_argument(
      "--output-dir",
      default="db_sim/attack_plots",
      help="Directory where visualization images will be saved.",
  )
  parser.add_argument(
      "--show",
      action="store_true",
      help="Display the matplotlib window in addition to saving the figure.",
  )
  return parser.parse_args()


def main() -> None:
  args = parse_args()

  engine = ChaosEngine()
  data_df = engine.chaos_engine_start()

  visualizer = ChaosVisualizer()
  output_paths = visualizer.plot_attack_type_timelines(
      data_df=data_df,
      output_dir=args.output_dir,
      show_plot=args.show,
  )

  attack_rows = data_df.filter(data_df["event_id"].str.starts_with("ATK_")).height
  print(f"Generated rows: {data_df.height}")
  print(f"Attack rows: {attack_rows}")
  print("Saved visualizations:")
  for output_path in output_paths:
      print(f"- {output_path}")


if __name__ == "__main__":
  main()
