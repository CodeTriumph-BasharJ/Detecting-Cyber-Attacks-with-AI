import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from main import app, health_check  # noqa: E402


def test_backend_app_metadata() -> None:
    assert app.title == "ACIRO API"
    assert app.version == "1.0.0"


def test_health_check_contract() -> None:
    payload = health_check()

    assert payload["status"] == "ok"
    assert "ACIRO API" in payload["message"]
