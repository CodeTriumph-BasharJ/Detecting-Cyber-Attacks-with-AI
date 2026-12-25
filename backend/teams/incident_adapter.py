"""
Maps POST /api/query attack JSON + LLM answer into frontend Incident shapes.

Mirrors frontend/src/app/services/queryAdapter.ts — only maps fields present in
the API response; does not invent severity, confidence, or recommended actions.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any

from models import Incident, IncidentDetail, IoC, PlaybookCitation, ReasoningStep


def _parse_attack_json(raw: Any) -> list[dict[str, Any]]:
    """Accept FE contract (JSON string) or detector list[str]/list[dict]."""
    if raw is None:
        return []

    if isinstance(raw, list):
        entries: list[dict[str, Any]] = []
        for item in raw:
            if isinstance(item, dict):
                entries.append(item)
            elif isinstance(item, str):
                cleaned = item.replace("\n\nEnd of Attack\n\n", "").strip()
                if not cleaned:
                    continue
                try:
                    parsed = json.loads(cleaned)
                except json.JSONDecodeError:
                    continue
                if isinstance(parsed, dict):
                    entries.append(parsed)
                elif isinstance(parsed, list):
                    entries.extend(p for p in parsed if isinstance(p, dict))
        return entries

    if not isinstance(raw, str) or not raw.strip():
        return []
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            return [p for p in parsed if isinstance(p, dict)]
        if isinstance(parsed, dict):
            return [parsed]
        return []
    except (json.JSONDecodeError, TypeError):
        return []


def _event_ids_to_map(iocs: dict[str, Any]) -> dict[str, str]:
    event_ids = iocs.get("event_ids")
    if isinstance(event_ids, dict):
        return {str(k): str(v) for k, v in event_ids.items()}
    return {}


def _build_iocs(iocs: dict[str, Any]) -> list[IoC]:
    result: list[IoC] = []

    ip = iocs.get("ip_address")
    if isinstance(ip, str):
        result.append(IoC(type="IP", value=ip))

    user_id = iocs.get("user_id")
    if isinstance(user_id, str):
        result.append(IoC(type="USER", value=user_id))

    session_id = iocs.get("session_id")
    if isinstance(session_id, str):
        result.append(IoC(type="HASH", value=session_id, source="session"))
    elif session_id is not None:
        result.append(IoC(type="HASH", value=str(session_id), source="session"))

    events = _event_ids_to_map(iocs)
    for event_id, ts in list(events.items())[:5]:
        result.append(IoC(type="HASH", value=event_id, source=ts))
    if len(events) > 5:
        result.append(IoC(type="HASH", value=f"+{len(events) - 5} more events"))

    return result


def _build_summary(attack_type: str, iocs: dict[str, Any]) -> str:
    events = _event_ids_to_map(iocs)
    event_count = len(events)
    ip = iocs.get("ip_address") if isinstance(iocs.get("ip_address"), str) else "unknown IP"
    user = iocs.get("user_id") if isinstance(iocs.get("user_id"), str) else "unknown user"

    if attack_type == "DATA_EXFILTRATION":
        assets = iocs.get("affected_assets")
        asset_count = len(assets) if isinstance(assets, list) else 0
        attempts = iocs.get("download_attempt_count")
        if not isinstance(attempts, (int, float)):
            attempts = event_count
        return (
            f"{int(attempts)} exfiltration attempt(s) from {ip} ({user}) "
            f"affecting {asset_count} asset(s)"
        )

    if attack_type == "BRUTE_FORCE":
        attempts = iocs.get("failed_attempt_count")
        if not isinstance(attempts, (int, float)):
            attempts = event_count
        return f"{int(attempts)} failed login attempt(s) from {ip} ({user})"
    
    if attack_type == "LATERAL_MOVEMENT":
        assets = iocs.get("affected_assets")
        asset_count = len(assets) if isinstance(assets, list) else 0
        return (
            f"{event_count} lateral movement event(s) from {ip} ({user}) "
            f"across {asset_count} asset(s)"
        )

    if attack_type == "PRIVILEGE_ESCALATION":
        return f"{event_count} privilege escalation event(s) from {ip} ({user})"

    return f"{event_count} event(s) detected from {ip} ({user})"


def _attack_entry_to_incident(entry: dict[str, Any], index: int) -> Incident | None:
    attack_type = str(entry.get("attack_type") or "UNKNOWN")
    iocs = entry.get("iocs") if isinstance(entry.get("iocs"), dict) else {}
    events = _event_ids_to_map(iocs)
    event_ids = list(events.keys())
    timestamps = list(events.values())

    incident_id = event_ids[0] if event_ids else f"{attack_type}-{index + 1}"
    timestamp = (
        timestamps[0]
        if timestamps
        else datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    )

    affected = iocs.get("affected_assets")
    affected_assets = [str(a) for a in affected] if isinstance(affected, list) else []

    return Incident(
        incident_id=incident_id,
        timestamp=timestamp,
        attack_type=attack_type,
        iocs=_build_iocs(iocs),
        affected_assets=affected_assets,
        summary=_build_summary(attack_type, iocs),
    )


def clean_answer_text(answer: str) -> str:
    cleaned = re.sub(r"\n*End of Query Answer\s*$", "", answer, flags=re.IGNORECASE)
    cleaned = re.sub(r"^Response\s+\d+:\s*", "", cleaned, flags=re.IGNORECASE)
    return cleaned.strip()


def parse_mitigations(answer: str) -> list[dict[str, Any]]:
    cleaned = clean_answer_text(answer)
    pattern = re.compile(
        r"(\d+)\.\s+\*\*(.+?)\*\*:\s*([\s\S]*?)(?=\n\d+\.\s+\*\*|$)"
    )
    items: list[dict[str, Any]] = []
    for match in pattern.finditer(cleaned):
        body = match.group(3).strip()
        page_refs = [
            m.group(0)
            for m in re.finditer(r"\(Source\s+\d+,\s*page\s+\d+\)", body, flags=re.IGNORECASE)
        ]
        items.append(
            {
                "number": int(match.group(1)),
                "title": match.group(2).strip(),
                "body": body,
                "pageRefs": page_refs,
            }
        )
    return items


def _parse_playbook_citations(answer: str) -> list[PlaybookCitation]:
    seen: set[str] = set()
    citations: list[PlaybookCitation] = []
    for match in re.finditer(
        r"\(Source\s+(\d+),\s*page\s+(\d+)\)", answer, flags=re.IGNORECASE
    ):
        key = f"{match.group(1)}-{match.group(2)}"
        if key in seen:
            continue
        seen.add(key)
        citations.append(
            PlaybookCitation(section=f"Source {match.group(1)}, Page {match.group(2)}")
        )
    return citations


def _mitigations_to_reasoning_steps(mitigations: list[dict[str, Any]]) -> list[ReasoningStep]:
    steps: list[ReasoningStep] = []
    for idx, item in enumerate(mitigations):
        body = str(item.get("body", ""))
        description_body = body.split("Reasoning:")[0].strip()
        steps.append(
            ReasoningStep(
                step_number=int(item.get("number") or idx + 1),
                description=f"{item.get('title', '')}: {description_body}",
                evidence=list(item.get("pageRefs") or []),
            )
        )
    return steps


def _fallback_reasoning_steps(answer: str) -> list[ReasoningStep]:
    paragraphs = [
        p.strip() for p in re.split(r"\n{2,}", clean_answer_text(answer)) if p.strip()
    ]
    if not paragraphs:
        return [
            ReasoningStep(
                step_number=1,
                description=(answer.strip() or "No reasoning available"),
                evidence=[],
            )
        ]
    return [
        ReasoningStep(
            step_number=idx + 1,
            description=re.sub(r"\*\*(.+?)\*\*", r"\1", text),
            evidence=[],
        )
        for idx, text in enumerate(paragraphs)
    ]


def _build_incident_detail(
    incident: Incident,
    answer: str,
    mitigations: list[dict[str, Any]],
    raw_attack_json: str,
) -> IncidentDetail:
    reasoning = (
        _mitigations_to_reasoning_steps(mitigations)
        if mitigations
        else _fallback_reasoning_steps(answer)
    )

    raw_logs: list[str] = []
    if raw_attack_json and raw_attack_json.strip():
        try:
            raw_logs.append(json.dumps(json.loads(raw_attack_json), indent=2))
        except (json.JSONDecodeError, TypeError):
            raw_logs.append(raw_attack_json)

    return IncidentDetail(
        **incident.model_dump(),
        reasoning_trace=reasoning,
        playbook_citations=_parse_playbook_citations(answer),
        raw_logs=raw_logs if raw_logs else [clean_answer_text(answer)],
    )


def adapt_query_response(response: dict[str, Any]) -> tuple[list[Incident], dict[str, IncidentDetail]]:
    """
    Convert a query pipeline dict into list + detail map for GET /incidents*.

    Expected keys: answer, brute_force, data_exfiltration, lateral_movement,
    privilege_escalation (JSON strings or detector lists). Missing keys default
    to an empty list.
    """
    answer = str(response.get("answer") or "")
    mitigations = parse_mitigations(answer)

    brute_force = response.get("brute_force") or "[]"
    data_exfiltration = response.get("data_exfiltration") or "[]"
    lateral_movement = response.get("lateral_movement") or "[]"
    privilege_escalation = response.get("privilege_escalation") or "[]"

    brute_entries = _parse_attack_json(brute_force)
    exfil_entries = _parse_attack_json(data_exfiltration)
    lateral_entries = _parse_attack_json(lateral_movement)
    priv_esc_entries = _parse_attack_json(privilege_escalation)

    raw_by_attack_type: dict[str, Any] = {
        "BRUTE_FORCE": brute_force,
        "DATA_EXFILTRATION": data_exfiltration,
        "LATERAL_MOVEMENT": lateral_movement,
        "PRIVILEGE_ESCALATION": privilege_escalation,
    }

    all_entries = [*brute_entries, *exfil_entries, *lateral_entries, *priv_esc_entries]

    incidents: list[Incident] = []
    details: dict[str, IncidentDetail] = {}

    for index, entry in enumerate(all_entries):
        incident = _attack_entry_to_incident(entry, index)
        if incident is None:
            continue

        raw_json = raw_by_attack_type.get(incident.attack_type, "[]")
        if not isinstance(raw_json, str):
            raw_json = json.dumps(raw_json, indent=2)

        incidents.append(incident)
        details[incident.incident_id] = _build_incident_detail(
            incident, answer, mitigations, raw_json
        )

    return incidents, details
