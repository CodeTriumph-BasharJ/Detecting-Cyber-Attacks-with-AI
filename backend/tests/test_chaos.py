import asyncio
import sys
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi import HTTPException

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from routers.chaos import GenerateLogRequest, chaos_generate  # noqa: E402


def test_chaos_generate_success() -> None:
    """generate_log succeeds → 200 with success=True."""
    with patch(
        "routers.chaos.generate_log",
        return_value={"success": True, "command": "--push-supabase --seed 67", "seed": 67},
    ):
        result = asyncio.run(chaos_generate(GenerateLogRequest()))

    assert result["success"] is True


def test_chaos_generate_supabase_failure_raises_500() -> None:
    """generate_log raises (Supabase push failed) → HTTPException 500."""
    with patch("routers.chaos.generate_log", side_effect=RuntimeError("chaos_engine.py exited with code 1")):
        with pytest.raises(HTTPException) as exc_info:
            asyncio.run(chaos_generate(GenerateLogRequest()))

    assert exc_info.value.status_code == 500


def test_chaos_generate_500_detail_contains_error() -> None:
    """The 500 detail string includes the underlying error message."""
    with patch("routers.chaos.generate_log", side_effect=RuntimeError("chaos_engine.py exited with code 1")):
        with pytest.raises(HTTPException) as exc_info:
            asyncio.run(chaos_generate(GenerateLogRequest()))

    assert "Chaos engine error" in exc_info.value.detail
    assert "chaos_engine.py exited with code 1" in exc_info.value.detail


def test_chaos_generate_missing_script_raises_500() -> None:
    """FileNotFoundError (bad script path) also surfaces as a 500."""
    with patch("routers.chaos.generate_log", side_effect=FileNotFoundError("chaos_engine.py not found")):
        with pytest.raises(HTTPException) as exc_info:
            asyncio.run(chaos_generate(GenerateLogRequest()))

    assert exc_info.value.status_code == 500