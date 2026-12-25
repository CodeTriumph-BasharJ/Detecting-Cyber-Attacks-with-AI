"""
Backend Team — Implementation Stub
=====================================
The backend team pastes or imports their logic into the functions below.

Instructions:
1. Implement `fetch_config()` and `save_config()` with your actual storage logic.
2. Return/accept dicts matching the SystemConfig shape (see models.py).
3. Do not change the function signatures.
"""

from models import SystemConfig, BiasProxyConfig

# In-memory config store — replace with a real database call
_config = SystemConfig(
    model_version="gpt-oss-120b",
    playbook_version="v2.3.1",
    bias_proxies=[
        BiasProxyConfig(field_name="department", is_blocked=True,  description="User's department/team"),
        BiasProxyConfig(field_name="seniority",  is_blocked=True,  description="Job level or title"),
        BiasProxyConfig(field_name="location",   is_blocked=True,  description="Geographic location"),
        BiasProxyConfig(field_name="work_hours", is_blocked=True,  description="Regular working hours"),
    ],
    log_retention_days=90,
    auto_block_threshold=0.85,
)


def fetch_config() -> SystemConfig:
    """
    Retrieve the current system configuration.

    Returns:
        A fully-populated SystemConfig object.
    """

    # ── BACKEND TEAM: replace everything below this line ──────────────────────

    return _config


def save_config(updates: dict) -> SystemConfig:
    """
    Apply a partial update to the system configuration and return the result.

    Args:
        updates: A dict of fields to update (partial — only provided fields change).

    Returns:
        The full updated SystemConfig object.
    """

    # ── BACKEND TEAM: replace everything below this line ──────────────────────

    global _config
    updated = _config.model_copy(update=updates)
    _config = updated
    return _config
