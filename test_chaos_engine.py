import argparse
import copy
import csv
import json
import random
import sys
import tempfile
import types
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch


sys.path.insert(0, str(Path(__file__).resolve().parent))

from chaos_engine import (  # noqa: E402
    ATTACK_TYPES,
    ATTACK_TYPE_VALUES,
    CHAINED_ATTACK_TYPE,
    DEFAULT_TRAFFIC_CONFIG_PATH,
    DEFAULT_TRAFFIC_PROFILE_CONFIG,
    ChaosEngine,
    LOG_FIELDS,
    TrafficProfile,
    _attack_counts_from_cli,
    _parse_attack_count_arg,
)
from traffic_profile_lab import build_lab  # noqa: E402
from visualize_logs import build_report, choose_bin_minutes, time_axis_bounds  # noqa: E402

try:
    import matplotlib  # noqa: F401

    HAS_MATPLOTLIB = True
except ModuleNotFoundError:
    HAS_MATPLOTLIB = False


class FakeComposable(str):
    def format(self, *args: object) -> "FakeComposable":
        text = str(self)
        for arg in args:
            text = text.replace("{}", str(arg), 1)
        return FakeComposable(text)


class FakeCursor:
    def __init__(self) -> None:
        self.executed: list[tuple[str, object]] = []
        self.executemany_calls: list[tuple[str, list[tuple[str, ...]]]] = []

    def __enter__(self) -> "FakeCursor":
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        return None

    def execute(self, query: object, params: object = None) -> None:
        self.executed.append((str(query), params))

    def executemany(self, query: object, params: list[tuple[str, ...]]) -> None:
        self.executemany_calls.append((str(query), params))


class FakeConnection:
    def __init__(self) -> None:
        self.cursor_obj = FakeCursor()
        self.committed = False

    def __enter__(self) -> "FakeConnection":
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        return None

    def cursor(self) -> FakeCursor:
        return self.cursor_obj

    def commit(self) -> None:
        self.committed = True


class FakePsycopg:
    def __init__(self) -> None:
        self.connections: list[FakeConnection] = []
        self.module = types.ModuleType("psycopg")
        self.module.sql = types.SimpleNamespace(
            SQL=lambda text: FakeComposable(text),
            Identifier=lambda value: FakeComposable(f'"{value}"'),
        )
        self.module.connect = self.connect

    def connect(self, db_url: str) -> FakeConnection:
        connection = FakeConnection()
        self.connections.append(connection)
        return connection


def sample_row(event_id: str = "EVT-00001", attack_type: str = "benign") -> dict[str, str]:
    return {
        "timestamp": "2026-06-04T23:00:00Z",
        "event_id": event_id,
        "source_ip": "10.0.1.2",
        "user_id": "u0001_eng",
        "department": "engineering",
        "seniority": "senior",
        "action": "login",
        "resource": "/auth/login",
        "status": "success",
        "session_id": "sess000001",
        "attack_type": attack_type,
    }


class TrafficProfileTests(unittest.TestCase):
    def test_default_profile_has_lunch_valley_and_higher_afternoon_peak(self) -> None:
        profile = TrafficProfile.load_default()

        morning_rate = profile.rate_at_minute(profile.morning_center_minutes)
        lunch_rate = profile.rate_at_minute(profile.lunch_time_minutes)
        afternoon_rate = profile.rate_at_minute(profile.afternoon_center_minutes)

        self.assertGreater(morning_rate, lunch_rate)
        self.assertGreater(afternoon_rate, lunch_rate)
        self.assertGreater(afternoon_rate, morning_rate)

    def test_custom_config_path_loads_independent_peak_values(self) -> None:
        payload = copy.deepcopy(DEFAULT_TRAFFIC_PROFILE_CONFIG)
        payload["morning_peak"]["amplitude_rate_per_minute"] = 0.25
        payload["afternoon_peak"]["amplitude_rate_per_minute"] = 0.85

        with tempfile.TemporaryDirectory() as tmp_dir:
            path = Path(tmp_dir) / "traffic.json"
            path.write_text(json.dumps(payload), encoding="utf-8")

            profile = TrafficProfile.from_path(path)

        self.assertEqual(profile.morning_peak.amplitude_rate_per_minute, 0.25)
        self.assertEqual(profile.afternoon_peak.amplitude_rate_per_minute, 0.85)
        self.assertGreater(
            profile.rate_at_minute(profile.afternoon_center_minutes),
            profile.rate_at_minute(profile.morning_center_minutes),
        )

    def test_invalid_profile_rejects_bad_sigma(self) -> None:
        payload = copy.deepcopy(DEFAULT_TRAFFIC_PROFILE_CONFIG)
        payload["morning_peak"]["sigma_minutes"] = 0

        with self.assertRaises(ValueError):
            TrafficProfile.from_mapping(payload)

    def test_arrival_solver_is_monotonic_and_repeats_days(self) -> None:
        profile = TrafficProfile.load_default()
        rng = random.Random(499)
        current = 0.0

        for _ in range(350):
            next_arrival = profile.next_arrival_elapsed_minute(current, rng)
            self.assertGreater(next_arrival, current)
            current = next_arrival

        self.assertGreater(current, profile.cycle_minutes)

    def test_workday_profile_stops_after_operational_hours(self) -> None:
        profile = TrafficProfile.from_mapping(
            copy.deepcopy(DEFAULT_TRAFFIC_PROFILE_CONFIG),
            traffic_window="workday",
        )

        self.assertGreater(profile.rate_at_minute(profile.workday_minutes - 1), 0)
        self.assertEqual(profile.rate_at_minute(profile.workday_minutes + 1), 0)

    def test_continuous_profile_keeps_baseline_after_workday(self) -> None:
        profile = TrafficProfile.from_mapping(
            copy.deepcopy(DEFAULT_TRAFFIC_PROFILE_CONFIG),
            traffic_window="continuous",
        )

        self.assertGreaterEqual(
            profile.rate_at_minute(profile.workday_minutes + 60),
            profile.baseline_rate_per_minute,
        )

    def test_flat_continuous_profile_is_constant_and_neutral_load(self) -> None:
        profile = TrafficProfile.flat(traffic_window="continuous")
        rates = [
            profile.rate_at_minute(minute)
            for minute in (0, 300, 600, 900, 1439)
        ]

        for rate in rates:
            self.assertAlmostEqual(rate, profile.baseline_rate_per_minute)
        self.assertAlmostEqual(profile.normalized_load_at_minute(900), 0.5)


class ChaosEngineTests(unittest.TestCase):
    def test_profile_run_hits_requested_count_and_keeps_schema_valid(self) -> None:
        engine = ChaosEngine(seed=499, log_length=1000, user_count=80)
        rows = engine.run()
        summary = engine.summarize(rows)

        self.assertEqual(len(rows), 1000)
        self.assertEqual(summary["schema_error_count"], 0)
        core_iocs = {
            k: v for k, v in summary["ioc_presence"].items() if k != "causal_chain"
        }
        self.assertTrue(all(core_iocs.values()))

    def test_tiny_run_exceeds_request_to_complete_attack_patterns(self) -> None:
        engine = ChaosEngine(seed=499, log_length=10, user_count=20)
        rows = engine.run()
        summary = engine.summarize(rows)

        self.assertGreater(len(rows), 10)
        self.assertEqual(summary["schema_error_count"], 0)
        core_iocs = {
            k: v for k, v in summary["ioc_presence"].items() if k != "causal_chain"
        }
        self.assertTrue(all(core_iocs.values()))

    def test_legacy_traffic_still_generates_valid_rows(self) -> None:
        engine = ChaosEngine(seed=499, log_length=300, user_count=40, legacy_traffic=True)
        rows = engine.run()
        summary = engine.summarize(rows)

        self.assertEqual(len(rows), 300)
        self.assertEqual(summary["schema_error_count"], 0)
        core_iocs = {
            k: v for k, v in summary["ioc_presence"].items() if k != "causal_chain"
        }
        self.assertTrue(all(core_iocs.values()))

    def test_legacy_traffic_alias_maps_to_legacy_mode(self) -> None:
        engine = ChaosEngine(
            seed=499,
            log_length=300,
            user_count=40,
            traffic_mode="gaussian",
            legacy_traffic=True,
        )

        self.assertEqual(engine.traffic_mode, "legacy")
        self.assertIsNone(engine.traffic_profile)

    def test_flat_continuous_engine_generates_valid_rows(self) -> None:
        engine = ChaosEngine(
            seed=499,
            log_length=300,
            user_count=40,
            traffic_mode="flat",
            traffic_window="continuous",
        )
        rows = engine.run()
        summary = engine.summarize(rows)

        self.assertGreaterEqual(len(rows), 300)
        self.assertEqual(summary["schema_error_count"], 0)
        self.assertEqual(engine.traffic_profile.traffic_window, "continuous")

    def test_attack_type_labels_match_event_kind(self) -> None:
        engine = ChaosEngine(seed=499, log_length=300, user_count=40)
        rows = engine.run()

        benign_rows = [row for row in rows if row["event_id"].startswith("EVT-")]
        attack_rows = [row for row in rows if row["event_id"].startswith("ATK-")]
        allowed_attack_labels = set(ATTACK_TYPES) | {CHAINED_ATTACK_TYPE}

        self.assertTrue(all(row["attack_type"] == "benign" for row in benign_rows))
        self.assertTrue(
            all(row["attack_type"] in allowed_attack_labels for row in attack_rows)
        )
        # All configurable attack types plus the mandatory chained campaign.
        self.assertEqual(
            {row["attack_type"] for row in attack_rows},
            set(ATTACK_TYPES) | {CHAINED_ATTACK_TYPE},
        )
        self.assertTrue(
            all(row["attack_type"] in ATTACK_TYPE_VALUES for row in rows)
        )

    def test_attack_campaigns_are_distributed_across_profile_run(self) -> None:
        engine = ChaosEngine(seed=499, log_length=1000, user_count=140)
        rows = engine.run()
        fmt = "%Y-%m-%dT%H:%M:%SZ"
        rows.sort(key=lambda row: row["timestamp"])
        first = datetime.strptime(rows[0]["timestamp"], fmt)
        last = datetime.strptime(rows[-1]["timestamp"], fmt)
        attack_rows = [row for row in rows if row["attack_type"] != "benign"]
        attack_offsets = [
            (datetime.strptime(row["timestamp"], fmt) - first).total_seconds() / 60.0
            for row in attack_rows
        ]
        run_span = (last - first).total_seconds() / 60.0

        self.assertGreater(max(attack_offsets), run_span * 0.5)
        self.assertGreater(max(attack_offsets) - min(attack_offsets), run_span * 0.4)

    def test_default_attack_counts_scale_with_large_runs(self) -> None:
        engine = ChaosEngine(seed=499, log_length=5000)

        self.assertEqual(engine.attack_counts, {attack: 2 for attack in ATTACK_TYPES})

    def test_attack_count_cli_no_values_preserves_default_scaling(self) -> None:
        engine = ChaosEngine(
            seed=499,
            log_length=5000,
            attack_counts=_attack_counts_from_cli(None),
        )

        self.assertEqual(engine.attack_counts, {attack: 2 for attack in ATTACK_TYPES})

    def test_attack_count_cli_single_value_overrides_one_type(self) -> None:
        attack_counts = _attack_counts_from_cli(
            [_parse_attack_count_arg("brute_force=3")]
        )
        engine = ChaosEngine(seed=499, log_length=5000, attack_counts=attack_counts)

        self.assertEqual(engine.attack_counts["brute_force"], 3)
        self.assertEqual(engine.attack_counts["lateral_movement"], 1)
        self.assertEqual(engine.attack_counts["privilege_escalation"], 1)
        self.assertEqual(engine.attack_counts["data_exfiltration"], 1)

    def test_attack_count_cli_multiple_values_are_exact(self) -> None:
        attack_counts = _attack_counts_from_cli(
            [
                _parse_attack_count_arg("brute_force=3"),
                _parse_attack_count_arg("data_exfiltration=2"),
            ]
        )
        engine = ChaosEngine(seed=499, log_length=5000, attack_counts=attack_counts)

        self.assertEqual(engine.attack_counts["brute_force"], 3)
        self.assertEqual(engine.attack_counts["data_exfiltration"], 2)
        self.assertEqual(engine.attack_counts["lateral_movement"], 1)
        self.assertEqual(engine.attack_counts["privilege_escalation"], 1)

    def test_attack_count_cli_zero_disables_attack_type(self) -> None:
        attack_counts = _attack_counts_from_cli(
            [_parse_attack_count_arg("brute_force=0")]
        )
        engine = ChaosEngine(seed=499, log_length=300, attack_counts=attack_counts)
        rows = engine.run()

        self.assertEqual(engine.attack_counts["brute_force"], 0)
        self.assertNotIn("brute_force", engine.required_attack_types)
        self.assertEqual(engine.attack_campaigns_started["brute_force"], 0)
        self.assertNotIn(
            "brute_force",
            {row["attack_type"] for row in rows if row["attack_type"] != "benign"},
        )

    def test_attack_count_cli_rejects_invalid_type(self) -> None:
        with self.assertRaises(argparse.ArgumentTypeError):
            _parse_attack_count_arg("unknown=1")

    def test_attack_count_cli_rejects_negative_count(self) -> None:
        with self.assertRaises(argparse.ArgumentTypeError):
            _parse_attack_count_arg("brute_force=-1")

    def test_explicit_attack_counts_do_not_scale_with_run_size(self) -> None:
        engine = ChaosEngine(
            seed=499,
            log_length=5000,
            attack_counts={"brute_force": 3, "data_exfiltration": 0},
        )

        self.assertEqual(engine.attack_counts["brute_force"], 3)
        self.assertEqual(engine.attack_counts["data_exfiltration"], 0)
        self.assertEqual(engine.attack_counts["lateral_movement"], 1)
        self.assertEqual(engine.attack_counts["privilege_escalation"], 1)

    def test_export_artifacts_overwrites_latest_by_default(self) -> None:
        engine = ChaosEngine(seed=499, log_length=20, user_count=20)
        rows = engine.run()

        with tempfile.TemporaryDirectory() as tmp_dir:
            result = engine.export_artifacts(rows, output_dir=tmp_dir, run_id="run_test_0001")

            self.assertEqual(Path(result["csv"]).name, "chaos_log_latest.csv")
            self.assertEqual(Path(result["jsonl"]).name, "chaos_log_latest.jsonl")
            self.assertEqual(Path(result["summary"]).name, "chaos_log_latest.summary.json")

    def test_export_artifacts_archive_mode_uses_run_id_names(self) -> None:
        engine = ChaosEngine(seed=499, log_length=20, user_count=20)
        rows = engine.run()

        with tempfile.TemporaryDirectory() as tmp_dir:
            result = engine.export_artifacts(
                rows,
                output_dir=tmp_dir,
                run_id="run_test_0001",
                archive_output=True,
            )

            self.assertEqual(Path(result["csv"]).name, "chaos_log_run_test_0001.csv")
            self.assertEqual(Path(result["jsonl"]).name, "chaos_log_run_test_0001.jsonl")
            self.assertEqual(
                Path(result["summary"]).name,
                "chaos_log_run_test_0001.summary.json",
            )

    def test_summary_export_includes_traffic_metadata(self) -> None:
        engine = ChaosEngine(
            seed=499,
            log_length=20,
            user_count=20,
            traffic_mode="flat",
            traffic_window="continuous",
        )
        rows = engine.run()

        with tempfile.TemporaryDirectory() as tmp_dir:
            result = engine.export_artifacts(
                rows,
                output_dir=tmp_dir,
                run_id="run_test_0001",
            )
            payload = json.loads(Path(result["summary"]).read_text(encoding="utf-8"))

        self.assertEqual(payload["traffic_mode"], "flat")
        self.assertEqual(payload["traffic_window"], "continuous")
        self.assertIn("traffic_profile.flat.json", payload["traffic_profile_source"])
        self.assertEqual(
            payload["effective_traffic_profile"]["traffic_window"],
            "continuous",
        )
        self.assertEqual(payload["attack_counts_requested"], engine.attack_counts)
        self.assertEqual(
            payload["summary"]["attack_counts_requested"],
            engine.attack_counts,
        )
        self.assertIn("attack_campaigns_started", payload)


class SupabasePushTests(unittest.TestCase):
    def test_push_to_supabase_uses_v1_schema_and_replaces_by_default(self) -> None:
        fake_psycopg = FakePsycopg()
        engine = ChaosEngine(seed=499, log_length=10)

        with patch.dict(sys.modules, {"psycopg": fake_psycopg.module}):
            result = engine.push_to_supabase(
                rows=[sample_row()],
                connection_url="postgresql://example",
                schema="public",
            )

        connection = fake_psycopg.connections[0]
        cursor = connection.cursor_obj
        executed_sql = "\n".join(query for query, _ in cursor.executed)
        create_sql = cursor.executed[0][0]
        alter_sql = cursor.executed[1][0]
        insert_sql = cursor.executemany_calls[0][0]
        inserted_rows = cursor.executemany_calls[0][1]

        self.assertEqual(result["table"], "public.Dummy_Data")
        self.assertEqual(result["inserted_rows"], 1)
        self.assertEqual(result["mode"], "replace")
        self.assertTrue(connection.committed)
        self.assertIn("CREATE TABLE IF NOT EXISTS", executed_sql)
        self.assertIn("ALTER TABLE", alter_sql)
        self.assertIn("ADD COLUMN IF NOT EXISTS attack_type TEXT", alter_sql)
        self.assertIn("DELETE FROM", executed_sql)
        self.assertIn("INSERT INTO", insert_sql)
        self.assertIn("attack_type", create_sql)
        self.assertIn("attack_type", insert_sql)
        self.assertEqual(create_sql.count(" TEXT"), len(LOG_FIELDS))
        self.assertNotIn("run_id", executed_sql)
        self.assertNotIn("run_id", insert_sql)
        self.assertNotIn("ingested_at", executed_sql)
        self.assertNotIn("ingested_at", insert_sql)
        self.assertEqual(inserted_rows, [tuple(sample_row()[field] for field in LOG_FIELDS)])

    def test_push_to_supabase_append_skips_delete(self) -> None:
        fake_psycopg = FakePsycopg()
        engine = ChaosEngine(seed=499, log_length=10)

        with patch.dict(sys.modules, {"psycopg": fake_psycopg.module}):
            result = engine.push_to_supabase(
                rows=[sample_row("EVT-00002")],
                connection_url="postgresql://example",
                table_name="Custom_Data",
                schema="audit",
                append=True,
            )

        cursor = fake_psycopg.connections[0].cursor_obj
        executed_sql = "\n".join(query for query, _ in cursor.executed)

        self.assertEqual(result["table"], "audit.Custom_Data")
        self.assertEqual(result["mode"], "append")
        self.assertNotIn("DELETE FROM", executed_sql)
        self.assertEqual(len(cursor.executemany_calls), 1)


class VisualToolTests(unittest.TestCase):
    def test_visualizer_time_helpers_keep_axis_nonnegative_and_auto_bin(self) -> None:
        self.assertEqual(time_axis_bounds(48.2, 30), (0.0, 60.0))
        self.assertEqual(time_axis_bounds(0, 30), (0.0, 30))
        self.assertEqual(choose_bin_minutes(48.2, None), 5)
        self.assertEqual(choose_bin_minutes(48.2, 10), 10)

    @unittest.skipUnless(HAS_MATPLOTLIB, "matplotlib is required for chart generation")
    def test_visualizer_writes_report_and_charts_from_csv(self) -> None:
        rows = [
            sample_row("EVT-00001", "benign"),
            {
                **sample_row("ATK-00001", "data_exfiltration"),
                "timestamp": "2026-06-04T23:05:00Z",
                "source_ip": "88.1.2.3",
                "action": "file_download",
                "resource": "/data/engineering/source.zip",
            },
        ]

        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_root = Path(tmp_dir)
            csv_path = tmp_root / "tiny_logs.csv"
            with csv_path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=LOG_FIELDS)
                writer.writeheader()
                writer.writerows(rows)

            result = build_report(
                input_path=csv_path,
                output_dir=tmp_root / "visuals",
                traffic_config_path=DEFAULT_TRAFFIC_CONFIG_PATH,
                bin_minutes=5,
            )

            self.assertTrue(Path(result["report"]).exists())
            self.assertEqual(len(result["charts"]), 6)
            self.assertTrue(all(Path(chart).exists() for chart in result["charts"]))
            self.assertEqual(Path(result["report"]).name, "latest_visual_report.html")
            self.assertEqual(
                {Path(chart).name for chart in result["charts"]},
                {
                    "latest_expected_rate.png",
                    "latest_observed_arrivals.png",
                    "latest_event_volume.png",
                    "latest_attack_timeline.png",
                    "latest_action_mix.png",
                    "latest_attack_counts.png",
                },
            )
            self.assertEqual(result["summary"]["total_rows"], 2)
            self.assertEqual(result["summary"]["attack_rows"], 1)

    @unittest.skipUnless(HAS_MATPLOTLIB, "matplotlib is required for chart generation")
    def test_visualizer_legacy_metadata_uses_observed_reference_chart(self) -> None:
        rows = [sample_row("EVT-00001", "benign")]

        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_root = Path(tmp_dir)
            csv_path = tmp_root / "tiny_logs.csv"
            with csv_path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=LOG_FIELDS)
                writer.writeheader()
                writer.writerows(rows)
            csv_path.with_suffix(".summary.json").write_text(
                json.dumps(
                    {
                        "run_id": "run_test_0001",
                        "traffic_mode": "legacy",
                        "traffic_window": "workday",
                        "traffic_profile_source": None,
                        "effective_traffic_profile": None,
                        "attack_counts_requested": {
                            "brute_force": 0,
                            "lateral_movement": 1,
                            "privilege_escalation": 1,
                            "data_exfiltration": 2,
                        },
                        "attack_campaigns_started": {
                            "lateral_movement": 1,
                            "privilege_escalation": 1,
                            "data_exfiltration": 2,
                        },
                        "summary": {},
                    }
                ),
                encoding="utf-8",
            )

            result = build_report(
                input_path=csv_path,
                output_dir=tmp_root / "visuals",
                bin_minutes=5,
            )

        self.assertEqual(result["summary"]["traffic_mode"], "legacy")
        self.assertEqual(
            result["summary"]["expected_rate_chart"],
            "legacy_observed_reference",
        )
        self.assertEqual(result["summary"]["attack_counts_requested"]["brute_force"], 0)
        self.assertEqual(result["summary"]["attack_campaigns_started"]["data_exfiltration"], 2)

    @unittest.skipUnless(HAS_MATPLOTLIB, "matplotlib is required for chart generation")
    def test_visualizer_explicit_mode_overrides_summary_metadata(self) -> None:
        rows = [sample_row("EVT-00001", "benign")]

        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_root = Path(tmp_dir)
            csv_path = tmp_root / "tiny_logs.csv"
            with csv_path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=LOG_FIELDS)
                writer.writeheader()
                writer.writerows(rows)
            csv_path.with_suffix(".summary.json").write_text(
                json.dumps(
                    {
                        "run_id": "run_test_0001",
                        "traffic_mode": "legacy",
                        "traffic_window": "workday",
                        "traffic_profile_source": None,
                        "effective_traffic_profile": None,
                        "summary": {},
                    }
                ),
                encoding="utf-8",
            )

            result = build_report(
                input_path=csv_path,
                output_dir=tmp_root / "visuals",
                traffic_config_path=DEFAULT_TRAFFIC_CONFIG_PATH,
                traffic_mode="gaussian",
                bin_minutes=5,
            )

        self.assertEqual(result["summary"]["traffic_mode"], "gaussian")
        self.assertEqual(result["summary"]["expected_rate_chart"], "traffic_profile")

    @unittest.skipUnless(HAS_MATPLOTLIB, "matplotlib is required for chart generation")
    def test_visualizer_archive_mode_uses_input_stem_names(self) -> None:
        rows = [sample_row("EVT-00001", "benign")]

        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_root = Path(tmp_dir)
            csv_path = tmp_root / "tiny_logs.csv"
            with csv_path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=LOG_FIELDS)
                writer.writeheader()
                writer.writerows(rows)

            result = build_report(
                input_path=csv_path,
                output_dir=tmp_root / "visuals",
                traffic_config_path=DEFAULT_TRAFFIC_CONFIG_PATH,
                bin_minutes=5,
                archive_output=True,
            )

            self.assertEqual(Path(result["report"]).name, "tiny_logs_visual_report.html")
            self.assertIn(
                "tiny_logs_expected_rate.png",
                {Path(chart).name for chart in result["charts"]},
            )

    def test_profile_lab_writes_slider_html_with_default_values(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            output_path = Path(tmp_dir) / "traffic_profile_lab.html"
            written = build_lab(DEFAULT_TRAFFIC_CONFIG_PATH, output_path)
            contents = Path(written).read_text(encoding="utf-8")

        self.assertIn("Chaos Traffic Profile Lab", contents)
        self.assertIn("baseline_rate_per_minute", contents)
        self.assertIn("morning_amplitude", contents)
        self.assertIn('input.type = "range"', contents)
        self.assertIn('"baseline_rate_per_minute":0.16', contents)


if __name__ == "__main__":
    unittest.main()
