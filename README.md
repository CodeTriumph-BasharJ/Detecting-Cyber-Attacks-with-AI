# Chaos Engine (`db_sim`)

Event-driven synthetic log generator for ACIRO. The engine produces benign traffic and 4 attack signatures, then supports:
- CSV export
- JSONL export
- Supabase (Postgres) push
- visual verification reports

## Setup

### 1) Python
Use Python 3.10+.

### 2) Local Setup (Virtual Environment)
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r db_sim/requirements.txt
```

### 3) Environment variables
Do **not** hardcode credentials. Set these in your shell (or a local `.env` loaded by your shell):

```bash
export SUPABASE_DB_URL='postgresql://<user>:<password>@<host>:5432/postgres'
export SUPABASE_TABLE='Dummy_Data'      # optional, default: Dummy_Data
export SUPABASE_SCHEMA='public'         # optional, default: public
```


## TL;DR
If you just want a generated dataset, run unit tests, and get a visual report with default settings:

```bash
python3 db_sim/chaos_engine.py
.\.venv\Scripts\python.exe -m unittest discover db_sim -p "test_*.py"
python3 db_sim/visualize_logs.py --input db_sim/output/chaos_log_latest.csv
```

## Command Map

| Script | Purpose | Default Output |
|---|---|---|
| `db_sim/chaos_engine.py` | Generate logs, export local artifacts, optionally push to Supabase. | `db_sim/output/chaos_log_latest.*` |
| `db_sim/visualize_logs.py` | Build an HTML/PNG visual verification report from an existing CSV or JSONL export. | `db_sim/output/visuals/latest_*` |
| `db_sim/traffic_profile_lab.py` | Generate a self-contained HTML page for tuning Gaussian traffic-profile variables. | `db_sim/output/visuals/traffic_profile_lab.html` |

## Common Recipes

Generate default logs and overwrite the latest CSV/JSONL/summary:

```bash
python3 db_sim/chaos_engine.py
```

Generate a custom-size run:

```bash
python3 db_sim/chaos_engine.py --seed 42 --log-length 2500 --user-count 120
```

Generate steady traffic across the full 24-hour cycle:

```bash
python3 db_sim/chaos_engine.py --traffic-mode flat --traffic-window continuous
```

Control attack campaign counts. These are attack campaigns, not raw attack rows:

```bash
python3 db_sim/chaos_engine.py --log-length 1000 --attack-count brute_force=3
```

Disable one attack type and increase another:

```bash
python3 db_sim/chaos_engine.py --log-length 1000 --attack-count brute_force=0 --attack-count data_exfiltration=2
```

Push generated rows to Supabase. This replaces the active target dataset by default:

```bash
python3 db_sim/chaos_engine.py --push-supabase
```

Create a visual verification report from the latest CSV:

```bash
python3 db_sim/visualize_logs.py --input db_sim/output/chaos_log_latest.csv
```

Generate the interactive traffic-profile lab:

```bash
python3 db_sim/traffic_profile_lab.py
```

## CLI Reference

### `chaos_engine.py`

| Option | Default | Values / Format | Purpose |
|---|---:|---|---|
| `--seed` | `499` | integer | RNG seed. Reuse the same seed and config for reproducible generation. |
| `--log-length` | `2300` | integer | Requested generated row count. Very small runs may exceed this to finish required attack campaigns. |
| `--user-count` | `140` | integer | Number of simulated users. |
| `--traffic-config` | selected by mode | path to JSON profile | Override the traffic profile JSON. |
| `--traffic-mode` | `gaussian` | `gaussian`, `flat`, `legacy` | Choose Gaussian profile arrivals, flat profile arrivals, or original per-user recurrence. |
| `--traffic-window` | `workday` | `workday`, `continuous` | Use workday-only arrivals or continue arrivals across the full cycle. |
| `--legacy-traffic` | off | flag | Deprecated alias for `--traffic-mode legacy`. |
| `--attack-count` | auto-scaled | `TYPE=COUNT`, repeatable | Set campaign count for one attack type. Valid types are `brute_force`, `lateral_movement`, `privilege_escalation`, `data_exfiltration`; `0` disables a type. |
| `--output-dir` | `db_sim/output` | directory path | Directory for CSV, JSONL, and summary exports. |
| `--run-id` | generated | string | Override the run trace label stored in summaries and archive filenames. |
| `--skip-csv` | off | flag | Do not write the CSV export. |
| `--skip-jsonl` | off | flag | Do not write the JSONL export. |
| `--skip-summary` | off | flag | Do not write the summary JSON export. |
| `--archive-output` | off | flag | Write `chaos_log_<run_id>.*` files instead of overwriting `chaos_log_latest.*`. |
| `--push-supabase` | off | flag | Push generated rows to Supabase/Postgres after local generation. |
| `--append-supabase` | off | flag | Append to the target Supabase table instead of replacing the active dataset. |
| `--supabase-table` | `SUPABASE_TABLE` or `Dummy_Data` | table name | Override the Supabase table name. |
| `--supabase-schema` | `SUPABASE_SCHEMA` or `public` | schema name | Override the Supabase schema name. |
| `--false-positive` | False | Boolean | Flag to create false positives in chaos engine |

### `visualize_logs.py`

| Option | Default | Values / Format | Purpose |
|---|---:|---|---|
| `--input` | required | CSV or JSONL path | Log export to visualize. |
| `--traffic-config` | summary/default profile | path to JSON profile | Override the profile used for profile-based expected-rate curves. |
| `--traffic-mode` | `auto` | `auto`, `gaussian`, `flat`, `legacy` | Choose expected-rate behavior. `auto` reads adjacent summary metadata when available. |
| `--traffic-window` | summary or `workday` | `workday`, `continuous` | Override the traffic window used for profile-based expected-rate curves. |
| `--output-dir` | `db_sim/output/visuals` | directory path | Directory for the HTML report and PNG charts. |
| `--bin-minutes` | auto | integer minutes | Aggregation bin size. Omit to auto-select based on run span. |
| `--archive-output` | off | flag | Write input-stem report/chart filenames instead of overwriting `latest_*`. |

### `traffic_profile_lab.py`

| Option | Default | Values / Format | Purpose |
|---|---:|---|---|
| `--traffic-config` | `db_sim/traffic_profile.default.json` | path to JSON profile | Initial values for the browser-side traffic profile sliders. |
| `--output` | `db_sim/output/visuals/traffic_profile_lab.html` | HTML path | Output path for the self-contained lab page. |

## Reproducibility Notes

`run_id` is a trace label for tying local artifacts together; it is not the
source of reproducibility by itself. Reproducibility comes from the seed plus
the generation configuration.

Summary JSON files currently record traffic metadata, effective traffic-profile
values, requested attack campaign counts, and completed attack campaigns. For a
fully repeatable test, keep the summary JSON alongside the CSV/JSONL export and
reuse the same seed/config values.

## Python APIs

Main class: `ChaosEngine`

### Core generation
- `run() -> List[Dict[str, str]]`
- `summarize(rows=None) -> Dict[str, Any]`
- `validate_schema(rows) -> List[str]`

Constructor traffic options:
- `traffic_mode`: `gaussian` (default), `flat`, or `legacy`.
- `traffic_window`: `workday` (default) or `continuous`.
- `traffic_config_path`: optional JSON profile path.
- `traffic_profile`: optional prebuilt `TrafficProfile`.
- `legacy_traffic=True`: deprecated alias for `traffic_mode='legacy'`.

Constructor attack options:
- `attack_counts`: optional mapping from attack type to campaign count. If
  omitted, campaign counts scale with requested log length. If partially
  supplied, unspecified attack types default to `1`.

### Export APIs
- `export_csv(rows, path) -> str`
- `export_jsonl(rows, path) -> str`
- `export_artifacts(rows, output_dir='db_sim/output', run_id=None, archive_output=False, ...) -> Dict[str, str]`

### Supabase API
- `push_to_supabase(rows, run_id=None, connection_url=None, table_name=None, schema=None, append=False) -> Dict[str, Any]`

Behavior:
- Creates target table if missing.
- Uses the default 11-column log schema: `timestamp`, `event_id`, `source_ip`, `user_id`, `department`, `seniority`, `action`, `resource`, `status`, `session_id`, `attack_type`.
- Adds `attack_type` to an existing target table if the column is missing.
- Replaces the active target dataset by default with `DELETE FROM <target>` before insert.
- `append=True` skips the delete and inserts rows after existing data.
- `run_id` remains local export metadata and is not written to Supabase.

### One-call pipeline API
- `run_pipeline(output_dir='db_sim/output', run_id=None, export_csv=True, export_jsonl=True, export_summary=True, archive_output=False, push_supabase=False, append_supabase=False, supabase_table=None, supabase_schema=None) -> Dict[str, Any]`

Returns run summary, export paths, and Supabase push result (if enabled).

## Output files

By default, files are written under `db_sim/output/`:
- `chaos_log_latest.csv`
- `chaos_log_latest.jsonl`
- `chaos_log_latest.summary.json`
- visual reports under `db_sim/output/visuals/`

Use `--archive-output` to preserve run-id filenames like
`chaos_log_<run_id>.csv`.

## Log schema

Generated rows use this field order:

```text
timestamp,event_id,source_ip,user_id,department,seniority,action,resource,status,session_id,attack_type
```

`attack_type` is `benign` for normal rows and one of `brute_force`,
`lateral_movement`, `privilege_escalation`, or `data_exfiltration` for attack
rows.

## Visual verification

`visualize_logs.py` reads an existing CSV or JSONL export and writes a local
HTML report plus PNG charts. The report includes the expected profile curve
when the run used profile-based traffic, observed benign arrivals, event
volume, attack timeline, action mix, and attack counts. For legacy traffic, the
expected-rate chart becomes an observed-arrivals reference because legacy
recurrence does not have a closed-form arrival-rate curve.

```bash
python3 db_sim/visualize_logs.py \
  --input db_sim/output/chaos_log_latest.csv \
  --output-dir db_sim/output/visuals
```

The visualizer defaults to `--traffic-mode auto`, which reads adjacent summary
metadata such as `chaos_log_latest.summary.json` when available. Use explicit
overrides when comparing an export against a different profile on purpose:

```bash
python3 db_sim/visualize_logs.py \
  --input db_sim/output/chaos_log_latest.csv \
  --traffic-mode gaussian \
  --traffic-window workday \
  --traffic-config db_sim/traffic_profile.default.json \
  --bin-minutes 30
```

By default, visual reports overwrite `latest_visual_report.html` and
`latest_*.png` chart files. Use `--archive-output` to keep input-stem report
and chart filenames.

`traffic_profile_lab.py` writes a self-contained HTML page with sliders for the
Gaussian profile variables. README files cannot reliably host interactive
slider behavior, so open the generated HTML in a browser instead.

```bash
python3 db_sim/traffic_profile_lab.py --output db_sim/output/visuals/traffic_profile_lab.html
```

## Traffic profile

Default benign traffic is controlled by `db_sim/traffic_profile.default.json`.
Flat benign traffic is controlled by `db_sim/traffic_profile.flat.json`. Both
profiles use a non-homogeneous Poisson process for session starts. The default
Gaussian profile uses a sum of two Gaussian peaks for the time-dependent
arrival rate:

```text
lambda(t) =
  baseline_rate
  + morning_amplitude * exp(-((t - (lunch_time - morning_distance))^2) / (2 * morning_sigma^2))
  + afternoon_amplitude * exp(-((t - (lunch_time + afternoon_distance))^2) / (2 * afternoon_sigma^2))
```

Where:
- `t` is minutes since the simulated workday start.
- `baseline_rate_per_minute` is the steady background session-arrival rate.
- `lunch_time_minutes` is the center of the lunch dip.
- `distance_from_lunch_minutes` positions each peak relative to lunch.
- `sigma_minutes` controls each peak's width/spread.
- `amplitude_rate_per_minute` controls each peak's height independently.

The engine samples `E ~ Exp(1)` and solves:

```text
integral(lambda(u), t_current, t_next) du = E
```

using a precomputed numerical integration table. If the requested
`--log-length` cannot fit naturally into one configured cycle, the cycle
repeats. With `--traffic-window workday`, arrivals are zero outside
`workday_minutes`; with `--traffic-window continuous`, arrivals continue across
the full `cycle_minutes`. Normal runs stop exactly at the requested row count
once all required attack campaigns have completed; very small requested counts
may produce extra rows so complete attack signatures are still present.

Attack campaign launch times are distributed across the estimated simulated run
horizon. Default campaign counts scale with larger requested log lengths; pass
explicit `attack_counts` from Python or repeat `--attack-count TYPE=COUNT` from
the CLI to pin exact campaign counts. These counts control attack campaigns,
not raw attack rows; each campaign expands into the rows needed for that attack
signature.

## Notes

- The engine generates logs in time order via a discrete-event scheduler.
- Stop condition is: reached target size **and** required attack campaigns are complete.
- For Sprint workflows, keep `run_id` per local exported dataset so runs are traceable without adding database columns.
