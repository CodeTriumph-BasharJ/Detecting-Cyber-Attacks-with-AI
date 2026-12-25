"""
AI Team — Implementation
========================
Owns the query pipeline and the in-memory incident store used by
GET /api/incidents and GET /api/incidents/{id}/trace.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
import sys

project_root = Path(__file__).resolve().parents[2]

if str(project_root) not in sys.path:
    sys.path.append(str(project_root))

from models import Incident, IncidentDetail
from teams.incident_adapter import adapt_query_response

# In-memory store populated after each successful POST /api/query
_incidents: list[Incident] = []
_incident_details: dict[str, IncidentDetail] = {}

_ATTACK_SUFFIX = "\n\nEnd of Attack\n\n"


def _normalize_attack_field(value) -> str:
    """
    Frontend expects a JSON *string* of an object array, e.g.
    '[{"attack_type":"BRUTE_FORCE","iocs":{...}}]'.

    Detectors return list[str] where each item is one attack JSON + suffix.
    """
    if value is None:
        return "[]"

    if isinstance(value, str):
        text = value.strip()
        if not text:
            return "[]"
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            return "[]"
        if isinstance(parsed, list):
            return json.dumps(parsed)
        if isinstance(parsed, dict):
            return json.dumps([parsed])
        return "[]"

    if isinstance(value, list):
        objects: list = []
        for item in value:
            if isinstance(item, dict):
                objects.append(item)
                continue
            if not isinstance(item, str):
                continue
            cleaned = item.replace(_ATTACK_SUFFIX, "").strip()
            if not cleaned:
                continue
            try:
                parsed = json.loads(cleaned)
            except json.JSONDecodeError:
                continue
            if isinstance(parsed, dict):
                objects.append(parsed)
            elif isinstance(parsed, list):
                objects.extend(p for p in parsed if isinstance(p, dict))
        return json.dumps(objects)

    return "[]"


def list_incidents() -> list[Incident]:
    """Return incidents from the last successful query (empty if none yet)."""
    return list(_incidents)


def get_incident_detail(incident_id: str) -> IncidentDetail:
    """
    Return detail for one incident.

    Raises:
        KeyError: if the id is unknown (router maps this to HTTP 404).
    """
    detail = _incident_details.get(incident_id)
    if detail is None:
        raise KeyError(f"Incident not found: {incident_id}")
    return detail


def replace_incidents_from_query(query_result: dict) -> list[Incident]:
    """Adapt a query pipeline result and replace the in-memory store."""
    global _incidents, _incident_details
    incidents, details = adapt_query_response(query_result)
    _incidents = incidents
    _incident_details = details
    return list(_incidents)


def clear_incidents() -> None:
    """Clear the store (tests / reset)."""
    global _incidents, _incident_details
    _incidents = []
    _incident_details = {}


def process_json_string(atk_str: str) -> list:
    """
    Optional legacy parser (unused by the live query path).

    Prefer adapt_query_response / replace_incidents_from_query for FE shapes.
    """
    incidents = list()

    atk_type_pattern = r'"attack_type":\s*"(.*?)"'
    atk_types = re.findall(atk_type_pattern, atk_str)

    pattern_events_timestamps = r'"event_ids":\s*(\{.*?\})'
    event_ids_timestamps = re.findall(pattern_events_timestamps, atk_str, re.DOTALL)

    pattern_userid = r'"user_id":\s*"(.*?)"'
    user_ids = re.findall(pattern_userid, atk_str)

    pattern_sessionid = r'"session_id":\s*"(.*?)"'
    session_ids = re.findall(pattern_sessionid, atk_str)

    pattern_ipaddress = r'"ip_address":\s*"(.*?)"'
    ip_addresses = re.findall(pattern_ipaddress, atk_str)

    pattern_assets_block = r'"affected_assets":\s*\[(.*?)\]'
    assets_block = re.findall(pattern_assets_block, atk_str, re.DOTALL)

    for index, (user_id, session_id, ip_address, atk_type) in enumerate(
        zip(user_ids, session_ids, ip_addresses, atk_types)
    ):
        for events in [event_ids_timestamps[index]]:
            events = re.sub(r"\s*\n\s*", "", events.replace("{", "").replace("}", "").replace('"', ""))
            atk_ids = re.sub(r":\s*\d+-\d+-\d+T\d+:\d+:\d+Z", "", events).split(",")
            atk_timestamps = re.sub(r"ATK-\d+\s*:\s*", "", events).split(",")
            assets_block_temp = ""

            if atk_type == "DATA_EXFILTRATION":
                assets_block_temp = re.sub(r"\s*\n*\s*", "", assets_block[index]).split(",")
            else:
                assets_block_temp = ["No Affected Assets"] * len(atk_timestamps)
                assets_block = ["No Affected Assets"] + assets_block

            for atk_id, timestamp, affected_asset in zip(
                atk_ids, atk_timestamps, assets_block_temp
            ):
                incidents.append(
                    Incident(
                        incident_id=atk_id.strip(),
                        timestamp=timestamp.strip(),
                        attack_type=atk_type,
                        iocs=[],
                        affected_assets=[affected_asset] if affected_asset else [],
                        summary=f"{atk_type} from {ip_address} ({user_id})",
                    )
                )
    return incidents


def run_ai_pipeline(
    query: str = "",
    bias_proxies: list | None = None,
    log_contents: bytes | None = None,
) -> dict:
    """
    Process a natural language query and optional log file.

    Args:
        query:         The analyst's natural language query.
        bias_proxies:  List of BiasProxyConfig (or dicts) from frontend settings.
        log_contents:  Raw bytes of an optional log JSON file, or None.
                       Detectors currently still read from Supabase; this is
                       accepted for the API contract and future local-corpus use.

    Returns:
        A dictionary of query answer and cyber attacks logs. Also refreshes
        the in-memory incident store used by GET /api/incidents*.
    """
    if bias_proxies is None:
        bias_proxies = []
    # Detectors / bias filter accept configs or field-name dicts
    proxy_payload = [
        p.model_dump() if hasattr(p, "model_dump") else p for p in bias_proxies
    ]
    # Reserved for future: parse log_contents into events when not using Supabase
    _ = log_contents
    from teams.ai_service import ai_service
    # ── AI TEAM: replace everything below this line ───────────────────────────
    # Lazy-init if chaos has not run in this process yet (needs Supabase data).
    llm = ai_service.get_llm(proxy_payload)
    llm.query_llm(query)

    answer_atks = llm.get_query_answer_and_attack_logs()

    query_answer = answer_atks[0]
    brute_force_atks = answer_atks[1]
    data_exfil_atks = answer_atks[2]
    lateral_movement_atks = answer_atks[3]
    privilege_escalation_atks = answer_atks[4]
    correlated_atks = answer_atks[5]

    answer_attack_logs = {
        "answer": query_answer if isinstance(query_answer, str) else str(query_answer),
        "brute_force": _normalize_attack_field(brute_force_atks),
        "data_exfiltration": _normalize_attack_field(data_exfil_atks),
        "lateral_movement": _normalize_attack_field(lateral_movement_atks),
        "privilege_escalation": _normalize_attack_field(privilege_escalation_atks),
        "correlated": _normalize_attack_field(correlated_atks),
    }

    # Persist FE-shaped incidents for Threat Map / Reasoning Dashboard REST
    replace_incidents_from_query(answer_attack_logs)

    return answer_attack_logs
