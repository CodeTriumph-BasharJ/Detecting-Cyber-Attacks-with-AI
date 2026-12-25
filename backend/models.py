"""
Shared data models used across all routers.
These must match the TypeScript types in the frontend's types/api.ts.
"""

from pydantic import BaseModel, Field
from typing import Literal, Optional


class BiasProxyConfig(BaseModel):
    field_name: str
    is_blocked: bool
    description: str


class IoC(BaseModel):
    type: Literal["IP", "HASH", "DOMAIN", "USER", "FILE", "PORT"]
    value: str
    source: Optional[str] = None


class PlaybookCitation(BaseModel):
    section: str


class ReasoningStep(BaseModel):
    step_number: int
    description: str
    evidence: list[str] = Field(default_factory=list)


class Incident(BaseModel):
    """Frontend Threat Map / list card shape (types/api.ts Incident)."""

    incident_id: str
    timestamp: str  # ISO 8601
    attack_type: str
    iocs: list[IoC] = Field(default_factory=list)
    affected_assets: list[str] = Field(default_factory=list)
    summary: str
    # Optional — only when the pipeline provides them (do not invent)
    severity: Optional[Literal["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"]] = None
    recommended_action: Optional[
        Literal[
            "REVOKE_ACCESS",
            "BLOCK_IP",
            "ESCALATE_TO_HUMAN",
            "MONITOR_ONLY",
            "QUARANTINE_DEVICE",
            "RESET_CREDENTIALS",
        ]
    ] = None
    confidence_score: Optional[float] = None
    status: Optional[
        Literal["NEW", "INVESTIGATING", "RESOLVED", "FALSE_POSITIVE"]
    ] = None


class IncidentDetail(Incident):
    """Frontend Reasoning Dashboard shape (types/api.ts IncidentDetail)."""

    reasoning_trace: list[ReasoningStep] = Field(default_factory=list)
    playbook_citations: list[PlaybookCitation] = Field(default_factory=list)
    raw_logs: list[str] = Field(default_factory=list)


class SystemConfig(BaseModel):
    model_config = {"protected_namespaces": ()}

    model_version: str
    playbook_version: str
    bias_proxies: list[BiasProxyConfig]
    log_retention_days: int
    auto_block_threshold: float  # 0.0 – 1.0

class LogCorpusEntry(BaseModel):
    id: str
    timestamp: str   # ISO 8601
    log_type: str
    source: str
    content: str
    processed: bool