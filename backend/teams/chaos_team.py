import os
import random
import subprocess
import sys
from pathlib import Path

# Locally: chaos_team.py lives at backend/teams/chaos_team.py, so parents[2]
# correctly resolves to the repo root.
# In the container: the Dockerfile does `COPY backend/ .`, which flattens
# backend/'s contents directly into /app -- so chaos_team.py ends up at
# /app/teams/chaos_team.py, one directory level shallower. parents[2] from
# there overshoots to "/". PROJECT_ROOT lets the container tell us where
# root actually is without changing local behavior.
_env_root = os.environ.get("PROJECT_ROOT")
project_root = Path(_env_root) if _env_root else Path(__file__).resolve().parents[2]

if str(project_root) not in sys.path:
    sys.path.append(str(project_root))


LOG_LENGTH = 10000

ATTACK_COUNTS = {
    "brute_force": 4,
    "lateral_movement": 4,
    "privilege_escalation": 4,
    "data_exfiltration": 4,
}


def generate_log(
    falsePositiveFlag: bool = False,
    seed: int | None = None,
) -> dict:
    """
    Execute the chaos engine script with the requested CLI arguments.
    log_length and attack_counts are hardcoded and not exposed to callers.
    A random seed is generated per call when seed is not provided.
    Returns a dict with success status and the exact command that was run.
    """
    if seed is None:
        seed = random.randint(1, 999)

    script_path = project_root / "db_sim" / "chaos_engine.py"
    flags = ["--push-supabase", "--seed", str(seed)]

    if falsePositiveFlag:
        flags.append("--false-positive")

    flags.extend(["--log-length", str(LOG_LENGTH)])

    for attack_type, count in ATTACK_COUNTS.items():
        flags.extend(["--attack-count", f"{attack_type}={count}"])

    command = [sys.executable, str(script_path), *flags]
    command_str = " ".join(flags)

    try:
        subprocess.run(command, check=True, cwd=str(project_root))
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(
            f"Chaos engine failed to execute successfully {exc.returncode}. "
            f"Command: {command_str}. Check logs for details."
        ) from exc

    return {
        "success": True,
        "command": command_str,
        "seed": seed,
    }