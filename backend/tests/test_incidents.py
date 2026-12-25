"""Tests for GET /api/incidents and GET /api/incidents/{id}/trace."""

import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from main import app  # noqa: E402
from teams import ai_team  # noqa: E402
from teams.incident_adapter import adapt_query_response  # noqa: E402


BRUTE_FORCE_SAMPLE = json.dumps(
    [
        {
            "attack_type": "BRUTE_FORCE",
            "iocs": {
                "ip_address": "10.0.0.5",
                "user_id": "jdoe",
                "session_id": "sess-1",
                "failed_attempt_count": 12,
                "event_ids": {
                    "ATK-1001": "2024-01-15T10:00:00Z",
                    "ATK-1002": "2024-01-15T10:01:00Z",
                },
            },
        }
    ]
)

DATA_EXFIL_SAMPLE = json.dumps(
    [
        {
            "attack_type": "DATA_EXFILTRATION",
            "iocs": {
                "ip_address": "10.0.0.9",
                "user_id": "asmith",
                "session_id": "sess-2",
                "download_attempt_count": 3,
                "affected_assets": ["db-prod", "s3-backup"],
                "event_ids": {"ATK-2001": "2024-01-16T12:00:00Z"},
            },
        }
    ]
)

SAMPLE_ANSWER = (
    "1. **Isolate host**: Block the source IP immediately "
    "(Source 1, page 12).\n"
    "2. **Reset credentials**: Force password reset for the user "
    "(Source 2, page 24)."
)


@pytest.fixture(autouse=True)
def _reset_store():
    ai_team.clear_incidents()
    yield
    ai_team.clear_incidents()


def test_adapt_query_response_builds_incidents() -> None:
    incidents, details = adapt_query_response(
        {
            "answer": SAMPLE_ANSWER,
            "brute_force": BRUTE_FORCE_SAMPLE,
            "data_exfiltration": DATA_EXFIL_SAMPLE,
        }
    )

    assert len(incidents) == 2
    assert incidents[0].incident_id == "ATK-1001"
    assert incidents[0].attack_type == "BRUTE_FORCE"
    assert "12 failed login" in incidents[0].summary
    assert incidents[1].incident_id == "ATK-2001"
    assert incidents[1].attack_type == "DATA_EXFILTRATION"
    assert "ATK-1001" in details
    assert len(details["ATK-1001"].reasoning_trace) >= 1
    assert any("Source 1" in c.section for c in details["ATK-1001"].playbook_citations)


def test_adapt_accepts_detector_list_of_json_strings() -> None:
    """Detectors return list[str] attack blobs — must still produce incidents."""
    from teams.ai_team import _normalize_attack_field

    raw_list = [
        json.dumps(
            {
                "attack_type": "BRUTE_FORCE",
                "iocs": {
                    "ip_address": "10.0.0.5",
                    "user_id": "jdoe",
                    "session_id": "sess-1",
                    "failed_attempt_count": 3,
                    "event_ids": {"ATK-9": "2024-01-15T10:00:00Z"},
                },
            },
            indent=2,
        )
        + "\n\nEnd of Attack\n\n"
    ]
    normalized = _normalize_attack_field(raw_list)
    incidents, _ = adapt_query_response(
        {"answer": SAMPLE_ANSWER, "brute_force": normalized, "data_exfiltration": "[]"}
    )
    assert len(incidents) == 1
    assert incidents[0].incident_id == "ATK-9"


def test_get_incidents_empty() -> None:
    client = TestClient(app)
    response = client.get("/api/incidents")
    assert response.status_code == 200
    assert response.json() == []


def test_get_incidents_after_store() -> None:
    ai_team.replace_incidents_from_query(
        {
            "answer": SAMPLE_ANSWER,
            "brute_force": BRUTE_FORCE_SAMPLE,
            "data_exfiltration": "[]",
        }
    )

    client = TestClient(app)
    response = client.get("/api/incidents")
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["incident_id"] == "ATK-1001"
    assert body[0]["attack_type"] == "BRUTE_FORCE"
    assert isinstance(body[0]["iocs"], list)


def test_get_incident_trace_success() -> None:
    ai_team.replace_incidents_from_query(
        {
            "answer": SAMPLE_ANSWER,
            "brute_force": BRUTE_FORCE_SAMPLE,
            "data_exfiltration": "[]",
        }
    )

    client = TestClient(app)
    response = client.get("/api/incidents/ATK-1001/trace")
    assert response.status_code == 200
    body = response.json()
    assert body["incident_id"] == "ATK-1001"
    assert "reasoning_trace" in body
    assert "playbook_citations" in body
    assert "raw_logs" in body
    assert len(body["reasoning_trace"]) >= 1


def test_get_incident_trace_not_found() -> None:
    client = TestClient(app)
    response = client.get("/api/incidents/missing-id/trace")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_get_incident_detail_raises_key_error() -> None:
    with pytest.raises(KeyError):
        ai_team.get_incident_detail("nope")
