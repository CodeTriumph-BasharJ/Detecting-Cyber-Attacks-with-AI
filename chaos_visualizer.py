from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import polars as po
from matplotlib.lines import Line2D


class ChaosVisualizer:
  """
  Visualization helper for Chaos Engine outputs.

  Produces color-coded timeline figures for:
  1) All attack types on one timeline.
  2) One separate timeline image for each attack type.
  """

  def __init__(
      self,
      attack_prefix: str = "ATK_",
      benign_color: str = "#C7CCD4",
  ) -> None:
      self.attack_prefix = attack_prefix
      self.benign_color = benign_color
      self.attack_type_colors = {
          "brute_force": "#D32F2F",
          "lateral_movement": "#1976D2",
          "privilege_escalation": "#F57C00",
          "data_exfiltration": "#7B1FA2",
          "unknown_attack": "#424242",
      }
      self.attack_type_labels = {
          "brute_force": "Brute Force",
          "lateral_movement": "Lateral Movement",
          "privilege_escalation": "Privilege Escalation",
          "data_exfiltration": "Data Exfiltration",
          "unknown_attack": "Unknown Attack",
      }

  def _prepare_events(self, data_df: po.DataFrame) -> po.DataFrame:
      required_columns = {
          "timestamp",
          "event_id",
          "source_ip",
          "user_id",
          "department",
          "seniority",
          "action",
          "resource",
          "status",
          "session_id",
      }
      missing_columns = required_columns.difference(set(data_df.columns))
      if missing_columns:
          raise ValueError(
              f"Input dataframe is missing required columns: {sorted(missing_columns)}"
          )

      events_df = data_df.sort(by=["timestamp", "event_id"]).with_row_index("event_index")
      events_df = events_df.with_columns(
          [
              po.col("timestamp")
              .cast(po.Utf8)
              .str.strptime(po.Datetime, format="%Y-%m-%dT%H:%M:%SZ", strict=False)
              .alias("timestamp_dt"),
              po.col("event_id").cast(po.Utf8).str.starts_with(self.attack_prefix).alias("is_attack"),
          ]
      )

      null_timestamps = events_df.filter(po.col("timestamp_dt").is_null()).height
      if null_timestamps > 0:
          raise ValueError(
              f"Unable to parse {null_timestamps} timestamp values for visualization."
          )

      return self._classify_attack_types(events_df)

  def _classify_attack_types(self, events_df: po.DataFrame) -> po.DataFrame:
      attack_condition = po.col("is_attack")
      events_df = events_df.with_columns(
          po.when(~attack_condition)
          .then(po.lit("benign"))
          .when((po.col("action") == "login") & (po.col("resource") == "/auth/login"))
          .then(po.lit("brute_force"))
          .when(po.col("action") == "ssh_connect")
          .then(po.lit("lateral_movement"))
          .when(po.col("action") == "sudo_exec")
          .then(po.lit("privilege_escalation"))
          .when(
              (po.col("action") == "file_download")
              & (~po.col("source_ip").str.starts_with("10.0"))
          )
          .then(po.lit("data_exfiltration"))
          .otherwise(po.lit("unknown_attack"))
          .alias("attack_type")
      )
      return events_df

  def _build_colors(
      self, attack_types: np.ndarray, focus_attack_type: str | None = None
  ) -> np.ndarray:
      default_other_attack_color = "#E4E7EB"
      colors = []

      for attack_type in attack_types:
          if attack_type == "benign":
              colors.append(self.benign_color)
              continue

          if focus_attack_type is None:
              colors.append(
                  self.attack_type_colors.get(attack_type, self.attack_type_colors["unknown_attack"])
              )
          elif attack_type == focus_attack_type:
              colors.append(
                  self.attack_type_colors.get(attack_type, self.attack_type_colors["unknown_attack"])
              )
          else:
              colors.append(default_other_attack_color)

      return np.array(colors)

  def _plot_timeline(
      self,
      events_df: po.DataFrame,
      title: str,
      output_path: str | None = None,
      focus_attack_type: str | None = None,
      show_plot: bool = False,
  ) -> plt.Figure:
      timestamps = events_df["timestamp_dt"].to_list()
      event_order = events_df["event_index"].to_list()
      attack_types = events_df["attack_type"].to_numpy()
      is_attack = events_df["is_attack"].to_numpy()

      point_sizes = np.where(is_attack, 22, 10)
      colors = self._build_colors(attack_types=attack_types, focus_attack_type=focus_attack_type)

      fig, ax = plt.subplots(figsize=(16, 6), constrained_layout=True)
      ax.scatter(
          timestamps,
          event_order,
          c=colors,
          s=point_sizes,
          alpha=0.9,
          edgecolors="none",
      )
      ax.set_title(title)
      ax.set_xlabel("Timestamp (UTC)")
      ax.set_ylabel("Event Order")
      ax.grid(alpha=0.25)
      ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M:%S"))

      if focus_attack_type is None:
          legend_handles = [
              Line2D(
                  [0],
                  [0],
                  marker="o",
                  color="w",
                  label="Benign",
                  markerfacecolor=self.benign_color,
                  markersize=8,
              )
          ]
          for attack_type, color in self.attack_type_colors.items():
              if events_df.filter(po.col("attack_type") == attack_type).height > 0:
                  legend_handles.append(
                      Line2D(
                          [0],
                          [0],
                          marker="o",
                          color="w",
                          label=self.attack_type_labels.get(attack_type, attack_type),
                          markerfacecolor=color,
                          markersize=8,
                      )
                  )
          ax.legend(handles=legend_handles, loc="upper left")
      else:
          focus_label = self.attack_type_labels.get(focus_attack_type, focus_attack_type)
          focus_color = self.attack_type_colors.get(
              focus_attack_type, self.attack_type_colors["unknown_attack"]
          )
          legend_handles = [
              Line2D(
                  [0],
                  [0],
                  marker="o",
                  color="w",
                  label="Benign",
                  markerfacecolor=self.benign_color,
                  markersize=8,
              ),
              Line2D(
                  [0],
                  [0],
                  marker="o",
                  color="w",
                  label=focus_label,
                  markerfacecolor=focus_color,
                  markersize=8,
              ),
          ]
          ax.legend(handles=legend_handles, loc="upper left")

      fig.autofmt_xdate()

      if output_path:
          fig.savefig(output_path, dpi=150)

      if show_plot:
          plt.show()
      else:
          plt.close(fig)

      return fig

  def plot_attack_type_timelines(
      self,
      data_df: po.DataFrame,
      output_dir: str = "db_sim/attack_plots",
      show_plot: bool = False,
  ) -> list[str]:
      events_df = self._prepare_events(data_df)
      if events_df.height == 0:
          raise ValueError("Input dataframe is empty; cannot build visualization.")

      output_root = Path(output_dir)
      output_root.mkdir(parents=True, exist_ok=True)

      attack_rows = events_df.filter(po.col("is_attack")).height
      output_paths = []

      combined_output = output_root / "attack_timeline_all_types.png"
      combined_title = (
          f"Chaos Timeline | Total={events_df.height} | Attack Rows={attack_rows}"
      )
      self._plot_timeline(
          events_df=events_df,
          title=combined_title,
          output_path=str(combined_output),
          focus_attack_type=None,
          show_plot=show_plot,
      )
      output_paths.append(str(combined_output))

      for attack_type in self.attack_type_colors.keys():
          attack_count = events_df.filter(po.col("attack_type") == attack_type).height
          if attack_count == 0:
              continue

          attack_label = self.attack_type_labels.get(attack_type, attack_type)
          filename = output_root / f"attack_timeline_{attack_type}.png"
          title = (
              f"{attack_label} Timeline | Total={events_df.height} | "
              f"{attack_label} Rows={attack_count}"
          )
          self._plot_timeline(
              events_df=events_df,
              title=title,
              output_path=str(filename),
              focus_attack_type=attack_type,
              show_plot=show_plot,
          )
          output_paths.append(str(filename))

      return output_paths
