from __future__ import annotations

import argparse
import bisect
import csv
import heapq
import json
import math
import os
import random
import sys
from collections import Counter, defaultdict, deque
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


DEFAULT_TRAFFIC_CONFIG_PATH = Path(__file__).with_name("traffic_profile.default.json")
DEFAULT_FLAT_TRAFFIC_CONFIG_PATH = Path(__file__).with_name("traffic_profile.flat.json")
DEFAULT_TRAFFIC_MODE = "gaussian"
DEFAULT_TRAFFIC_WINDOW = "workday"
TRAFFIC_MODES = ("gaussian", "flat", "legacy")
TRAFFIC_WINDOWS = ("workday", "continuous")

DEFAULT_TRAFFIC_PROFILE_CONFIG: Dict[str, Any] = {
    "workday_minutes": 600,
    "cycle_minutes": 1440,
    "lunch_time_minutes": 300,
    "baseline_rate_per_minute": 0.16,
    "integration_step_minutes": 1.0,
    "morning_peak": {
        "distance_from_lunch_minutes": 150,
        "sigma_minutes": 55,
        "amplitude_rate_per_minute": 0.55,
    },
    "afternoon_peak": {
        "distance_from_lunch_minutes": 150,
        "sigma_minutes": 60,
        "amplitude_rate_per_minute": 0.65,
    },
    "action_gap_seconds": {
        "low_load": {"min": 18, "max": 90},
        "high_load": {"min": 3, "max": 24},
    },
}

DEFAULT_FLAT_TRAFFIC_PROFILE_CONFIG: Dict[str, Any] = {
    "workday_minutes": 600,
    "cycle_minutes": 1440,
    "lunch_time_minutes": 300,
    "baseline_rate_per_minute": 0.16,
    "integration_step_minutes": 1.0,
    "morning_peak": {
        "distance_from_lunch_minutes": 150,
        "sigma_minutes": 55,
        "amplitude_rate_per_minute": 0.0,
    },
    "afternoon_peak": {
        "distance_from_lunch_minutes": 150,
        "sigma_minutes": 60,
        "amplitude_rate_per_minute": 0.0,
    },
    "action_gap_seconds": {
        "low_load": {"min": 18, "max": 90},
        "high_load": {"min": 3, "max": 24},
    },
}

DEFAULT_LOGS_PER_ATTACK_CAMPAIGN = 2500


DEPARTMENTS = {
    "engineering": "eng",
    "finance": "fin",
    "human resources": "hr",
    "marketing": "mkt",
    "operations": "ops",
}

SENIORITIES = ["junior", "mid", "senior", "lead", "director"]

ACTIONS = [
    "login",
    "logout",
    "file_access",
    "file_download",
    "file_upload",
    "ssh_connect",
    "sudo_exec",
    "role_change",
]

STATUS_VALUES = ["success", "failure"]

LOG_FIELDS = [
    "timestamp",
    "event_id",
    "source_ip",
    "user_id",
    "department",
    "seniority",
    "action",
    "resource",
    "status",
    "session_id",
    "attack_type",
]

FILE_RESOURCES = [
    "/data/finance/quarterly.xlsx",
    "/data/operations/manufacturing_sop.pdf",
    "/data/supplychain/parts_info.xlsx",
    "/data/manufacturing/part_x45_components.xlsx",
    "/data/manufacturing/part_x15_components.xlsx",
    "/data/manufacturing/part_x25_components.xlsx",
    "/data/manufacturing/part_x65_components.xlsx",
    "/data/operations/legal_compliance.pdf",
    "/data/operations/yearly_budget.pdf",
    "/data/human_resources/employees_contract.pdf",
    "/data/hr/employee_records.csv",
    "/data/engineering/source.zip",
]

SUDO_RESOURCES = [
    "/usr/bin/passwd",
    "/usr/bin/id",
    "/etc/hosts",
    "/etc/sudoers",
    "/etc/shadow",
    "/var/log/auth.log",
    "/etc/fstab",
]

ROLE_CHANGE_RESOURCES = [
    "/user/change/duty",
    "/user/assign/duty",
    "/user/remove/duty",
    "/user/swap/duty",
    "/user/start/shift",
    "/user/end/shift",
    "/user/change/status",
    "/user/set/availability",
    "/user/go/offline",
    "/user/grant/permission",
    "/user/revoke/permission",
]

ATTACK_TYPES = [
    "brute_force",
    "lateral_movement",
    "privilege_escalation",
    "data_exfiltration",
]

# Compound, causally-chained attack: a brute-force campaign that succeeds
# and pivots straight into privileged/sensitive activity in the resulting
# session. This is not part of ATTACK_TYPES (it isn't configurable via
# --attack-count and never scales with log_length) -- exactly one of these
# chains is emitted per engine run so the Tier 3 causal-correlation logic
# (brute force -> compromise -> sensitive access) always has a compound
# incident to find.
CHAINED_ATTACK_TYPE = "credential_compromise_chain"

ATTACK_TYPE_VALUES = ["benign", *ATTACK_TYPES, CHAINED_ATTACK_TYPE]


@dataclass
class LogEvent:
    timestamp: str
    event_id: str
    source_ip: str
    user_id: str
    department: str
    seniority: str
    action: str
    resource: str
    status: str
    session_id: str
    attack_type: str


@dataclass
class UserState:
    user_num: int
    department: str
    department_abbrev: str
    seniority: str
    home_ip: str
    prior_sudo_exec: int = 0
    active_session_id: Optional[str] = None
    active_source_ip: Optional[str] = None
    # Transient per-session counters to keep benign sessions below IOC thresholds
    session_ssh_targets: set[str] = field(default_factory=set, compare=False)
    session_sudo_count: int = field(default=0, compare=False)
    session_external_download_count: int = field(default=0, compare=False)


@dataclass(order=True)
class ScheduledEvent:
    time: datetime
    priority: int
    sequence: int
    kind: str = field(compare=False)
    user_index: int = field(compare=False)
    payload: Dict[str, Any] = field(compare=False, default_factory=dict)


@dataclass(frozen=True)
class TrafficPeak:
    distance_from_lunch_minutes: float
    sigma_minutes: float
    amplitude_rate_per_minute: float


@dataclass
class TrafficProfile:
    """
    Non-homogeneous Poisson arrival profile for benign session starts.

    Time is measured in minutes from the simulated workday start. In workday
    mode, arrivals are zero after workday_minutes. In continuous mode, the
    baseline continues through the full cycle.
    """

    workday_minutes: float
    cycle_minutes: float
    lunch_time_minutes: float
    baseline_rate_per_minute: float
    morning_peak: TrafficPeak
    afternoon_peak: TrafficPeak
    integration_step_minutes: float
    low_load_gap_seconds: Tuple[int, int]
    high_load_gap_seconds: Tuple[int, int]
    traffic_window: str = DEFAULT_TRAFFIC_WINDOW
    source: str = "inline"
    _grid_minutes: List[float] = field(init=False, repr=False, default_factory=list)
    _cumulative_arrivals: List[float] = field(init=False, repr=False, default_factory=list)
    _min_active_rate_per_minute: float = field(init=False, repr=False, default=0.0)
    _max_rate_per_minute: float = field(init=False, repr=False, default=0.0)

    def __post_init__(self) -> None:
        self._validate()
        self._build_cumulative_table()

    @classmethod
    def default(cls, traffic_window: str = DEFAULT_TRAFFIC_WINDOW) -> "TrafficProfile":
        return cls.from_mapping(
            DEFAULT_TRAFFIC_PROFILE_CONFIG,
            source="built-in default",
            traffic_window=traffic_window,
        )

    @classmethod
    def flat(cls, traffic_window: str = DEFAULT_TRAFFIC_WINDOW) -> "TrafficProfile":
        if DEFAULT_FLAT_TRAFFIC_CONFIG_PATH.exists():
            return cls.from_path(
                DEFAULT_FLAT_TRAFFIC_CONFIG_PATH,
                traffic_window=traffic_window,
            )
        return cls.from_mapping(
            DEFAULT_FLAT_TRAFFIC_PROFILE_CONFIG,
            source="built-in flat",
            traffic_window=traffic_window,
        )

    @classmethod
    def from_path(
        cls,
        path: str | Path,
        traffic_window: Optional[str] = None,
    ) -> "TrafficProfile":
        config_path = Path(path)
        with config_path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
        if not isinstance(payload, dict):
            raise ValueError(f"Traffic config must be a JSON object: {config_path}")
        return cls.from_mapping(payload, source=str(config_path), traffic_window=traffic_window)

    @classmethod
    def load_default(cls, traffic_window: str = DEFAULT_TRAFFIC_WINDOW) -> "TrafficProfile":
        if DEFAULT_TRAFFIC_CONFIG_PATH.exists():
            return cls.from_path(DEFAULT_TRAFFIC_CONFIG_PATH, traffic_window=traffic_window)
        return cls.default(traffic_window=traffic_window)

    @classmethod
    def from_mapping(
        cls,
        payload: Dict[str, Any],
        source: str = "inline",
        traffic_window: Optional[str] = None,
    ) -> "TrafficProfile":
        gaps = payload.get("action_gap_seconds", {})
        if not isinstance(gaps, dict):
            raise ValueError("traffic profile action_gap_seconds must be an object")
        effective_window = traffic_window or str(
            payload.get("traffic_window", DEFAULT_TRAFFIC_WINDOW)
        )

        return cls(
            workday_minutes=cls._required_float(payload, "workday_minutes"),
            cycle_minutes=cls._required_float(payload, "cycle_minutes"),
            lunch_time_minutes=cls._required_float(payload, "lunch_time_minutes"),
            baseline_rate_per_minute=cls._required_float(
                payload, "baseline_rate_per_minute"
            ),
            morning_peak=cls._peak_from_mapping(payload.get("morning_peak"), "morning_peak"),
            afternoon_peak=cls._peak_from_mapping(
                payload.get("afternoon_peak"), "afternoon_peak"
            ),
            integration_step_minutes=cls._required_float(
                payload, "integration_step_minutes"
            ),
            low_load_gap_seconds=cls._gap_from_mapping(gaps.get("low_load"), "low_load"),
            high_load_gap_seconds=cls._gap_from_mapping(gaps.get("high_load"), "high_load"),
            traffic_window=effective_window,
            source=source,
        )

    @staticmethod
    def _required_float(payload: Dict[str, Any], key: str) -> float:
        if key not in payload:
            raise ValueError(f"traffic profile missing required field: {key}")
        try:
            return float(payload[key])
        except (TypeError, ValueError) as exc:
            raise ValueError(f"traffic profile field {key} must be numeric") from exc

    @classmethod
    def _peak_from_mapping(cls, payload: Any, key: str) -> TrafficPeak:
        if not isinstance(payload, dict):
            raise ValueError(f"traffic profile {key} must be an object")
        return TrafficPeak(
            distance_from_lunch_minutes=cls._required_float(
                payload, "distance_from_lunch_minutes"
            ),
            sigma_minutes=cls._required_float(payload, "sigma_minutes"),
            amplitude_rate_per_minute=cls._required_float(
                payload, "amplitude_rate_per_minute"
            ),
        )

    @staticmethod
    def _gap_from_mapping(payload: Any, key: str) -> Tuple[int, int]:
        if not isinstance(payload, dict):
            raise ValueError(f"traffic profile action_gap_seconds.{key} must be an object")
        try:
            min_seconds = int(payload["min"])
            max_seconds = int(payload["max"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(
                f"traffic profile action_gap_seconds.{key} requires numeric min/max"
            ) from exc
        return (min_seconds, max_seconds)

    @property
    def expected_arrivals_per_cycle(self) -> float:
        return self._cumulative_arrivals[-1]

    @property
    def active_minutes(self) -> float:
        if self.traffic_window == "continuous":
            return self.cycle_minutes
        return self.workday_minutes

    @property
    def morning_center_minutes(self) -> float:
        return self.lunch_time_minutes - self.morning_peak.distance_from_lunch_minutes

    @property
    def afternoon_center_minutes(self) -> float:
        return self.lunch_time_minutes + self.afternoon_peak.distance_from_lunch_minutes

    def with_window(self, traffic_window: str) -> "TrafficProfile":
        return TrafficProfile(
            workday_minutes=self.workday_minutes,
            cycle_minutes=self.cycle_minutes,
            lunch_time_minutes=self.lunch_time_minutes,
            baseline_rate_per_minute=self.baseline_rate_per_minute,
            morning_peak=self.morning_peak,
            afternoon_peak=self.afternoon_peak,
            integration_step_minutes=self.integration_step_minutes,
            low_load_gap_seconds=self.low_load_gap_seconds,
            high_load_gap_seconds=self.high_load_gap_seconds,
            traffic_window=traffic_window,
            source=self.source,
        )

    def to_mapping(self) -> Dict[str, Any]:
        return {
            "workday_minutes": self.workday_minutes,
            "cycle_minutes": self.cycle_minutes,
            "lunch_time_minutes": self.lunch_time_minutes,
            "baseline_rate_per_minute": self.baseline_rate_per_minute,
            "integration_step_minutes": self.integration_step_minutes,
            "traffic_window": self.traffic_window,
            "morning_peak": {
                "distance_from_lunch_minutes": self.morning_peak.distance_from_lunch_minutes,
                "sigma_minutes": self.morning_peak.sigma_minutes,
                "amplitude_rate_per_minute": self.morning_peak.amplitude_rate_per_minute,
            },
            "afternoon_peak": {
                "distance_from_lunch_minutes": self.afternoon_peak.distance_from_lunch_minutes,
                "sigma_minutes": self.afternoon_peak.sigma_minutes,
                "amplitude_rate_per_minute": self.afternoon_peak.amplitude_rate_per_minute,
            },
            "action_gap_seconds": {
                "low_load": {
                    "min": self.low_load_gap_seconds[0],
                    "max": self.low_load_gap_seconds[1],
                },
                "high_load": {
                    "min": self.high_load_gap_seconds[0],
                    "max": self.high_load_gap_seconds[1],
                },
            },
        }

    def _validate(self) -> None:
        if self.traffic_window not in TRAFFIC_WINDOWS:
            raise ValueError(
                f"traffic profile traffic_window must be one of {TRAFFIC_WINDOWS}"
            )
        if self.workday_minutes <= 0:
            raise ValueError("traffic profile workday_minutes must be greater than 0")
        if self.cycle_minutes < self.workday_minutes:
            raise ValueError(
                "traffic profile cycle_minutes must be greater than or equal to workday_minutes"
            )
        if not 0 <= self.lunch_time_minutes <= self.workday_minutes:
            raise ValueError("traffic profile lunch_time_minutes must be within the workday")
        if self.baseline_rate_per_minute < 0:
            raise ValueError("traffic profile baseline_rate_per_minute cannot be negative")
        if self.integration_step_minutes <= 0:
            raise ValueError("traffic profile integration_step_minutes must be greater than 0")

        for name, peak in (
            ("morning_peak", self.morning_peak),
            ("afternoon_peak", self.afternoon_peak),
        ):
            if peak.distance_from_lunch_minutes < 0:
                raise ValueError(f"traffic profile {name} distance cannot be negative")
            if peak.sigma_minutes <= 0:
                raise ValueError(f"traffic profile {name} sigma_minutes must be greater than 0")
            if peak.amplitude_rate_per_minute < 0:
                raise ValueError(f"traffic profile {name} amplitude cannot be negative")

        if not 0 <= self.morning_center_minutes <= self.workday_minutes:
            raise ValueError("traffic profile morning peak center must be within the workday")
        if not 0 <= self.afternoon_center_minutes <= self.workday_minutes:
            raise ValueError("traffic profile afternoon peak center must be within the workday")

        for name, gap in (
            ("low_load", self.low_load_gap_seconds),
            ("high_load", self.high_load_gap_seconds),
        ):
            if gap[0] <= 0 or gap[1] <= 0 or gap[0] > gap[1]:
                raise ValueError(
                    f"traffic profile action_gap_seconds.{name} must satisfy 0 < min <= max"
                )

    def _build_cumulative_table(self) -> None:
        grid = [0.0]
        while grid[-1] < self.cycle_minutes:
            grid.append(min(self.cycle_minutes, grid[-1] + self.integration_step_minutes))

        cumulative = [0.0]
        active_rates: List[float] = []
        previous_minute = grid[0]
        previous_rate = self._rate_at_cycle_minute(previous_minute)
        if previous_rate > 0:
            active_rates.append(previous_rate)

        for minute in grid[1:]:
            rate = self._rate_at_cycle_minute(minute)
            cumulative.append(
                cumulative[-1] + ((previous_rate + rate) / 2.0) * (minute - previous_minute)
            )
            previous_minute = minute
            previous_rate = rate
            if rate > 0:
                active_rates.append(rate)

        if cumulative[-1] <= 0:
            raise ValueError("traffic profile must produce at least one expected arrival per cycle")

        self._grid_minutes = grid
        self._cumulative_arrivals = cumulative
        self._min_active_rate_per_minute = min(active_rates) if active_rates else 0.0
        self._max_rate_per_minute = max(active_rates) if active_rates else 0.0

    def _rate_at_cycle_minute(self, minute: float) -> float:
        if minute < 0 or minute > self.active_minutes:
            return 0.0
        morning_peak = math.exp(
            -((minute - self.morning_center_minutes) ** 2)
            / (2.0 * self.morning_peak.sigma_minutes**2)
        )
        afternoon_peak = math.exp(
            -((minute - self.afternoon_center_minutes) ** 2)
            / (2.0 * self.afternoon_peak.sigma_minutes**2)
        )
        return (
            self.baseline_rate_per_minute
            + self.morning_peak.amplitude_rate_per_minute * morning_peak
            + self.afternoon_peak.amplitude_rate_per_minute * afternoon_peak
        )

    def rate_at_minute(self, elapsed_minutes: float) -> float:
        local_minute = elapsed_minutes % self.cycle_minutes
        return self._rate_at_cycle_minute(local_minute)

    def normalized_load_at_minute(self, elapsed_minutes: float) -> float:
        if self._max_rate_per_minute <= 0:
            return 0.0
        rate = self.rate_at_minute(elapsed_minutes)
        if rate <= 0:
            return 0.0
        rate_span = self._max_rate_per_minute - self._min_active_rate_per_minute
        if rate_span <= 1e-9:
            return 0.5
        return min(
            1.0,
            max(0.0, (rate - self._min_active_rate_per_minute) / rate_span),
        )

    def sample_action_gap_seconds(self, elapsed_minutes: float, rng: random.Random) -> int:
        load = self.normalized_load_at_minute(elapsed_minutes)
        min_seconds = round(
            self.low_load_gap_seconds[0]
            + (self.high_load_gap_seconds[0] - self.low_load_gap_seconds[0]) * load
        )
        max_seconds = round(
            self.low_load_gap_seconds[1]
            + (self.high_load_gap_seconds[1] - self.low_load_gap_seconds[1]) * load
        )
        min_seconds = max(1, min_seconds)
        max_seconds = max(min_seconds, max_seconds)
        return rng.randint(min_seconds, max_seconds)

    def _integral_within_cycle(self, minute: float) -> float:
        if minute <= 0:
            return 0.0
        if minute >= self.cycle_minutes:
            return self.expected_arrivals_per_cycle

        idx = bisect.bisect_right(self._grid_minutes, minute)
        if idx == 0:
            return 0.0

        left_idx = idx - 1
        right_idx = idx
        if right_idx >= len(self._grid_minutes):
            return self._cumulative_arrivals[-1]

        left_minute = self._grid_minutes[left_idx]
        right_minute = self._grid_minutes[right_idx]
        left_value = self._cumulative_arrivals[left_idx]
        right_value = self._cumulative_arrivals[right_idx]
        if right_minute == left_minute:
            return left_value
        ratio = (minute - left_minute) / (right_minute - left_minute)
        return left_value + (right_value - left_value) * ratio

    def cumulative_arrivals_at(self, elapsed_minutes: float) -> float:
        elapsed_minutes = max(0.0, elapsed_minutes)
        cycles = math.floor(elapsed_minutes / self.cycle_minutes)
        local_minute = elapsed_minutes - (cycles * self.cycle_minutes)
        return (
            cycles * self.expected_arrivals_per_cycle
            + self._integral_within_cycle(local_minute)
        )

    def _minute_at_cycle_integral(self, target_arrivals: float) -> float:
        if target_arrivals <= 0:
            return 0.0
        if target_arrivals >= self.expected_arrivals_per_cycle:
            return self.cycle_minutes

        idx = bisect.bisect_left(self._cumulative_arrivals, target_arrivals)
        if idx <= 0:
            return 0.0

        left_value = self._cumulative_arrivals[idx - 1]
        right_value = self._cumulative_arrivals[idx]
        left_minute = self._grid_minutes[idx - 1]
        right_minute = self._grid_minutes[idx]
        if right_value == left_value:
            return left_minute
        ratio = (target_arrivals - left_value) / (right_value - left_value)
        return left_minute + (right_minute - left_minute) * ratio

    def elapsed_minute_at_cumulative_arrivals(self, target_arrivals: float) -> float:
        if target_arrivals <= 0:
            return 0.0
        cycle_count = math.floor(target_arrivals / self.expected_arrivals_per_cycle)
        within_cycle = target_arrivals - (
            cycle_count * self.expected_arrivals_per_cycle
        )
        if within_cycle == 0 and cycle_count > 0:
            cycle_count -= 1
            within_cycle = self.expected_arrivals_per_cycle
        return (
            cycle_count * self.cycle_minutes
            + self._minute_at_cycle_integral(within_cycle)
        )

    def next_arrival_elapsed_minute(
        self, current_elapsed_minutes: float, rng: random.Random
    ) -> float:
        increment = rng.expovariate(1.0)
        target = self.cumulative_arrivals_at(current_elapsed_minutes) + increment
        return self.elapsed_minute_at_cumulative_arrivals(target)


class ChaosEngine:
    """
    Discrete-event Chaos Engine.

    The engine maintains a min-heap of scheduled events and repeatedly pops
    the next event in time order until enough rows are generated.
    """

    def __init__(
        self,
        seed: Optional[int] = None,
        log_length: int = 2200,
        user_count: int = 140,
        external_benign_ip_ratio: float = 0.05,
        attack_counts: Optional[Dict[str, int]] = None,
        min_session_actions: int = 4,
        max_session_actions: int = 10,
        start_time: Optional[datetime] = None,
        traffic_config_path: Optional[str | Path] = None,
        traffic_profile: Optional[TrafficProfile] = None,
        traffic_mode: str = DEFAULT_TRAFFIC_MODE,
        traffic_window: str = DEFAULT_TRAFFIC_WINDOW,
        legacy_traffic: bool = False,
        false_positive_flag: bool = False,
    ):
        self.rng = random.Random(seed)
        self.log_length_limit = max(1, int(log_length))
        self.user_count = max(5, int(user_count))
        self.external_benign_ip_ratio = external_benign_ip_ratio
        self.min_session_actions = min_session_actions
        self.max_session_actions = max_session_actions
        self.start_time = (
            start_time.astimezone(timezone.utc).replace(microsecond=0)
            if start_time is not None
            else datetime.now(timezone.utc).replace(microsecond=0)
        )
        effective_traffic_mode = "legacy" if legacy_traffic else traffic_mode
        if effective_traffic_mode not in TRAFFIC_MODES:
            raise ValueError(f"traffic_mode must be one of {TRAFFIC_MODES}")
        if traffic_window not in TRAFFIC_WINDOWS:
            raise ValueError(f"traffic_window must be one of {TRAFFIC_WINDOWS}")

        self.traffic_mode = effective_traffic_mode
        self.traffic_window = traffic_window
        self.legacy_traffic = self.traffic_mode == "legacy"
        if self.legacy_traffic:
            self.traffic_profile = None
        elif traffic_profile is not None:
            self.traffic_profile = traffic_profile.with_window(traffic_window)
        elif traffic_config_path is not None:
            self.traffic_profile = TrafficProfile.from_path(
                traffic_config_path,
                traffic_window=traffic_window,
            )
        elif self.traffic_mode == "flat":
            self.traffic_profile = TrafficProfile.flat(traffic_window=traffic_window)
        else:
            self.traffic_profile = TrafficProfile.load_default(traffic_window=traffic_window)

        default_attack_count = (
            1
            if attack_counts is not None
            else self._default_attack_campaign_count()
        )
        self.attack_counts = {attack: default_attack_count for attack in ATTACK_TYPES}
        if attack_counts:
            for key, value in attack_counts.items():
                if key in self.attack_counts and value >= 0:
                    self.attack_counts[key] = int(value)

        self.required_attack_types = {
            attack for attack, count in self.attack_counts.items() if count > 0
        }

        self.users: List[UserState] = self._generate_users(self.user_count)
        self.logs: List[LogEvent] = []

        self._heap: List[ScheduledEvent] = []
        self._event_sequence = 0
        self._event_counter = 0
        self._attack_counter = 0
        self._session_counter = 0
        self._pending_attack_rows = 0

        self.attack_campaigns_started: Counter = Counter()
        self.attack_types_seen: set[str] = set()

    def _generate_users(self, count: int) -> List[UserState]:
        users: List[UserState] = []
        departments = list(DEPARTMENTS.keys())
        seniority_weights = [0.28, 0.24, 0.2, 0.16, 0.12]

        for user_num in range(1, count + 1):
            department = self.rng.choice(departments)
            seniority = self.rng.choices(SENIORITIES, weights=seniority_weights, k=1)[0]
            users.append(
                UserState(
                    user_num=user_num,
                    department=department,
                    department_abbrev=DEPARTMENTS[department],
                    seniority=seniority,
                    home_ip=self._random_internal_ip(),
                )
            )
        return users

    def _next_session_id(self) -> str:
        self._session_counter += 1
        return f"sess{self._session_counter:06d}"

    def _next_event_id(self, is_attack: bool) -> str:
        if is_attack:
            self._attack_counter += 1
            return f"ATK-{self._attack_counter:05d}"
        self._event_counter += 1
        return f"EVT-{self._event_counter:05d}"

    def _random_internal_ip(self) -> str:
        return f"10.0.{self.rng.randint(1, 254)}.{self.rng.randint(1, 254)}"

    def _random_external_ip(self) -> str:
        while True:
            first = self.rng.randint(11, 223)
            if first in {10, 127, 172, 192}:
                continue
            return f"{first}.{self.rng.randint(1, 254)}.{self.rng.randint(1, 254)}.{self.rng.randint(1, 254)}"

    def _schedule(
        self,
        at: datetime,
        kind: str,
        user_index: int,
        payload: Optional[Dict[str, Any]] = None,
        priority: int = 10,
    ) -> None:
        self._event_sequence += 1
        heapq.heappush(
            self._heap,
            ScheduledEvent(
                time=at,
                priority=priority,
                sequence=self._event_sequence,
                kind=kind,
                user_index=user_index,
                payload=payload or {},
            ),
        )

    def _emit_log(
        self,
        at: datetime,
        user: UserState,
        action: str,
        status: str,
        resource: str,
        source_ip: str,
        session_id: str,
        is_attack: bool,
        attack_type: Optional[str] = None,
    ) -> None:
        event_attack_type = attack_type if is_attack else "benign"
        if event_attack_type not in ATTACK_TYPE_VALUES:
            raise ValueError(f"Unsupported attack_type: {event_attack_type}")

        event = LogEvent(
            timestamp=at.strftime("%Y-%m-%dT%H:%M:%SZ"),
            event_id=self._next_event_id(is_attack=is_attack),
            source_ip=source_ip,
            user_id=f"u{user.user_num:04d}_{user.department_abbrev}",
            department=user.department,
            seniority=user.seniority,
            action=action,
            resource=resource,
            status=status,
            session_id=session_id,
            attack_type=event_attack_type,
        )
        self.logs.append(event)
        if is_attack:
            self.attack_types_seen.add(event_attack_type)

    def _resource_for_action(self, action: str) -> str:
        if action == "login":
            return "/auth/login"
        if action == "logout":
            return "/session/exit"
        if action in {"file_access", "file_download", "file_upload"}:
            return self.rng.choice(FILE_RESOURCES)
        if action == "ssh_connect":
            return self._random_internal_ip()
        if action == "sudo_exec":
            return self.rng.choice(SUDO_RESOURCES)
        if action == "role_change":
            return self.rng.choice(ROLE_CHANGE_RESOURCES)
        raise ValueError(f"Unsupported action: {action}")

    def _elapsed_minutes(self, at: datetime) -> float:
        return max(0.0, (at - self.start_time).total_seconds() / 60.0)

    def _choose_inactive_user_index(self) -> Optional[int]:
        candidates = [
            idx for idx, user in enumerate(self.users) if user.active_session_id is None
        ]
        if not candidates:
            return None
        return self.rng.choice(candidates)

    def _schedule_next_profile_arrival(self, current_time: datetime) -> None:
        if self.traffic_profile is None:
            return
        elapsed_minutes = self._elapsed_minutes(current_time)
        next_elapsed_minutes = self.traffic_profile.next_arrival_elapsed_minute(
            elapsed_minutes, self.rng
        )
        self._schedule(
            at=self.start_time + timedelta(minutes=next_elapsed_minutes),
            kind="profile_session_arrival",
            user_index=-1,
            priority=20,
        )

    def _benign_action_gap_seconds(self, at: datetime) -> int:
        if self.traffic_profile is None:
            return self.rng.randint(3, 45)
        return self.traffic_profile.sample_action_gap_seconds(
            self._elapsed_minutes(at), self.rng
        )

    def _benign_first_action_gap_seconds(self, at: datetime) -> int:
        if self.traffic_profile is None:
            return self.rng.randint(4, 20)
        return self.traffic_profile.sample_action_gap_seconds(
            self._elapsed_minutes(at), self.rng
        )

    def _benign_logout_gap_seconds(self, at: datetime) -> int:
        if self.traffic_profile is None:
            return self.rng.randint(5, 30)
        return self.traffic_profile.sample_action_gap_seconds(
            self._elapsed_minutes(at), self.rng
        )

    def _default_attack_campaign_count(self) -> int:
        return max(1, math.ceil(self.log_length_limit / DEFAULT_LOGS_PER_ATTACK_CAMPAIGN))

    def _estimated_session_row_count(self) -> float:
        average_actions = (self.min_session_actions + self.max_session_actions) / 2.0
        return 2.0 + average_actions

    def _estimate_run_horizon_minutes(self) -> float:
        target_sessions = max(1.0, self.log_length_limit / self._estimated_session_row_count())
        if self.traffic_profile is not None:
            return max(
                60.0,
                self.traffic_profile.elapsed_minute_at_cumulative_arrivals(target_sessions),
            )
        sessions_per_minute = max(1.0, len(self.users) / 30.0)
        return max(20.0, min(90.0, target_sessions / sessions_per_minute))

    def _attack_campaign_sequence(self) -> List[str]:
        campaigns: List[str] = []
        for attack_type, count in self.attack_counts.items():
            campaigns.extend([attack_type] * max(0, int(count)))
        self.rng.shuffle(campaigns)
        return campaigns

    def _schedule_attack_campaigns(self) -> None:
        campaigns = self._attack_campaign_sequence()
        horizon_minutes = self._estimate_run_horizon_minutes()
        edge_padding = min(30.0, max(5.0, horizon_minutes * 0.08))

        if campaigns:
            usable_horizon = max(1.0, horizon_minutes - (edge_padding * 2.0))
            spacing = usable_horizon / (len(campaigns) + 1)
            jitter_minutes = min(20.0, spacing * 0.25)

            for idx, attack_type in enumerate(campaigns):
                base_offset = edge_padding + (spacing * (idx + 1))
                jitter = self.rng.uniform(-jitter_minutes, jitter_minutes)
                launch_offset = min(
                    max(edge_padding, base_offset + jitter),
                    max(edge_padding, horizon_minutes - edge_padding),
                )
                self._schedule(
                    at=self.start_time + timedelta(minutes=launch_offset),
                    kind="launch_attack",
                    user_index=-1,
                    payload={"attack_type": attack_type},
                    priority=1,
                )

        # Exactly one attack chain per run, independent of the configured attack_counts
        chained_offset = self.rng.uniform(
            edge_padding, max(edge_padding, horizon_minutes - edge_padding)
        )
        self._schedule(
            at=self.start_time + timedelta(minutes=chained_offset),
            kind="launch_attack",
            user_index=-1,
            payload={"attack_type": CHAINED_ATTACK_TYPE},
            priority=1,
        )

    def _required_attacks_complete(self) -> bool:
        for attack_type, count in self.attack_counts.items():
            if count > 0 and self.attack_campaigns_started[attack_type] < count:
                return False
        if self.attack_campaigns_started[CHAINED_ATTACK_TYPE] < 1:
            return False
        return self._pending_attack_rows == 0

    def _bootstrap_events(self) -> None:
        if self.traffic_profile is None:
            # Stagger initial user sessions across the first 90 minutes.
            for idx, _ in enumerate(self.users):
                first_start = self.start_time + timedelta(seconds=self.rng.randint(0, 5400))
                self._schedule(first_start, "session_start", idx, priority=20)
        else:
            self._schedule_next_profile_arrival(self.start_time)

        self._schedule_attack_campaigns()

    def _pick_benign_action(self) -> str:
        options = [
            "file_access",
            "file_download",
            "file_upload",
            "ssh_connect",
            "sudo_exec",
            "role_change",
        ]
        weights = [0.28, 0.18, 0.16, 0.18, 0.06, 0.14]
        return self.rng.choices(options, weights=weights, k=1)[0]

    def _handle_profile_session_arrival(self, event: ScheduledEvent) -> None:
        if len(self.logs) < self.log_length_limit:
            user_index = self._choose_inactive_user_index()
            if user_index is not None:
                self._schedule(
                    at=event.time,
                    kind="session_start",
                    user_index=user_index,
                    priority=20,
                )

        if len(self.logs) < self.log_length_limit:
            self._schedule_next_profile_arrival(event.time)

    def _handle_session_start(self, event: ScheduledEvent) -> None:
        user = self.users[event.user_index]
        if user.active_session_id is not None:
            return

        session_id = self._next_session_id()
        source_ip = (
            self._random_external_ip()
            if self.rng.random() < self.external_benign_ip_ratio
            else user.home_ip
        )
        user.active_session_id = session_id
        user.active_source_ip = source_ip

        # initialize per-session transient counters
        user.session_ssh_targets.clear()
        user.session_sudo_count = 0
        user.session_external_download_count = 0

        self._emit_log(
            at=event.time,
            user=user,
            action="login",
            status="success",
            resource="/auth/login",
            source_ip=source_ip,
            session_id=session_id,
            is_attack=False,
        )

        action_count = self.rng.randint(self.min_session_actions, self.max_session_actions)
        self._schedule(
            at=event.time + timedelta(seconds=self._benign_first_action_gap_seconds(event.time)),
            kind="session_action",
            user_index=event.user_index,
            payload={"remaining": action_count},
            priority=30,
        )

    def _handle_session_action(self, event: ScheduledEvent) -> None:
        user = self.users[event.user_index]
        if user.active_session_id is None or user.active_source_ip is None:
            return
        # Pick a benign action but avoid actions that would cross IOC thresholds
        action = None
        for _ in range(5):
            candidate = self._pick_benign_action()
            # disallow SSH if it would reach 5 distinct internal targets (IOC threshold)
            if candidate == "ssh_connect" and len(user.session_ssh_targets) >= 4:
                continue
            # disallow sudo_exec if it would reach >=2 in-session sudo (IOC threshold)
            if candidate == "sudo_exec" and user.session_sudo_count >= 1:
                continue
            # disallow external file_download if it would reach >=10 external downloads (IOC threshold)
            if (
                candidate == "file_download"
                and not user.active_source_ip.startswith("10.0.")
                and user.session_external_download_count >= 9
            ):
                continue
            action = candidate
            break
        if action is None:
            # fallback to a safe action that won't trigger IOC thresholds
            for fallback in ("file_access", "file_upload", "role_change", "ssh_connect"):
                if fallback == "ssh_connect" and len(user.session_ssh_targets) >= 4:
                    continue
                if fallback == "sudo_exec" and user.session_sudo_count >= 1:
                    continue
                if (
                    fallback == "file_download"
                    and not user.active_source_ip.startswith("10.0.")
                    and user.session_external_download_count >= 9
                ):
                    continue
                action = fallback
                break
        # As a final guard, ensure action is set
        if action is None:
            action = "file_access"
        success_bias = 0.78 if action != "sudo_exec" else 0.62
        status = "success" if self.rng.random() < success_bias else "failure"
        resource = self._resource_for_action(action)

        self._emit_log(
            at=event.time,
            user=user,
            action=action,
            status=status,
            resource=resource,
            source_ip=user.active_source_ip,
            session_id=user.active_session_id,
            is_attack=False,
        )

        if action == "sudo_exec":
            user.prior_sudo_exec += 1
            user.session_sudo_count += 1
        if action == "ssh_connect":
            # resource is an internal IP generated by _resource_for_action
            user.session_ssh_targets.add(resource)
        if action == "file_download" and not user.active_source_ip.startswith("10.0."):
            user.session_external_download_count += 1

        remaining = int(event.payload.get("remaining", 0)) - 1
        if remaining > 0:
            self._schedule(
                at=event.time + timedelta(seconds=self._benign_action_gap_seconds(event.time)),
                kind="session_action",
                user_index=event.user_index,
                payload={"remaining": remaining},
                priority=30,
            )
            return

        self._schedule(
            at=event.time + timedelta(seconds=self._benign_logout_gap_seconds(event.time)),
            kind="session_end",
            user_index=event.user_index,
            priority=40,
        )

    def _handle_session_end(self, event: ScheduledEvent) -> None:
        user = self.users[event.user_index]
        if user.active_session_id is None or user.active_source_ip is None:
            return

        self._emit_log(
            at=event.time,
            user=user,
            action="logout",
            status="success",
            resource="/session/exit",
            source_ip=user.active_source_ip,
            session_id=user.active_session_id,
            is_attack=False,
        )

        user.active_session_id = None
        user.active_source_ip = None

        # clear transient per-session counters
        user.session_ssh_targets.clear()
        user.session_sudo_count = 0
        user.session_external_download_count = 0

        if self.traffic_profile is None:
            self._schedule(
                at=event.time + timedelta(seconds=self.rng.randint(60, 1800)),
                kind="session_start",
                user_index=event.user_index,
                priority=20,
            )

    def _choose_attack_user_index(self, attack_type: str) -> int:
        if attack_type == "privilege_escalation":
            candidates = [
                idx for idx, user in enumerate(self.users) if user.prior_sudo_exec == 0
            ]
            if candidates:
                return self.rng.choice(candidates)
        return self.rng.randrange(0, len(self.users))

    def _schedule_attack_row(
        self,
        at: datetime,
        user_index: int,
        attack_type: str,
        action: str,
        status: str,
        source_ip: str,
        session_id: str,
        resource: str,
    ) -> None:
        self._pending_attack_rows += 1
        self._schedule(
            at=at,
            kind="emit_attack_row",
            user_index=user_index,
            payload={
                "attack_type": attack_type,
                "action": action,
                "status": status,
                "source_ip": source_ip,
                "session_id": session_id,
                "resource": resource,
            },
            priority=5,
        )

    def _launch_brute_force(self, at: datetime) -> None:
        attack_type = "brute_force"
        user_index = self._choose_attack_user_index(attack_type)
        source_ip = self._random_external_ip()
        session_id = self._next_session_id()
        fail_count = self.rng.randint(10, 30)

        current = at
        for _ in range(fail_count):
            self._schedule_attack_row(
                at=current,
                user_index=user_index,
                attack_type=attack_type,
                action="login",
                status="failure",
                source_ip=source_ip,
                session_id=session_id,
                resource="/auth/login",
            )
            current += timedelta(seconds=self.rng.randint(4, 12))

        current += timedelta(seconds=self.rng.randint(2, 8))
        self._schedule_attack_row(
            at=current,
            user_index=user_index,
            attack_type=attack_type,
            action="login",
            status="success",
            source_ip=source_ip,
            session_id=session_id,
            resource="/auth/login",
        )

        self.attack_campaigns_started[attack_type] += 1

    def _launch_lateral_movement(self, at: datetime) -> None:
        attack_type = "lateral_movement"
        user_index = self._choose_attack_user_index(attack_type)
        user = self.users[user_index]
        session_id = self._next_session_id()
        source_ip = user.home_ip

        current = at
        self._schedule_attack_row(
            at=current,
            user_index=user_index,
            attack_type=attack_type,
            action="login",
            status="success",
            source_ip=source_ip,
            session_id=session_id,
            resource="/auth/login",
        )

        target_count = self.rng.randint(5, 10)
        targets = set()
        while len(targets) < target_count:
            targets.add(self._random_internal_ip())

        for target in targets:
            current += timedelta(seconds=self.rng.randint(8, 40))
            self._schedule_attack_row(
                at=current,
                user_index=user_index,
                attack_type=attack_type,
                action="ssh_connect",
                status="success",
                source_ip=source_ip,
                session_id=session_id,
                resource=target,
            )

        self.attack_campaigns_started[attack_type] += 1

    def _launch_privilege_escalation(self, at: datetime) -> None:
        attack_type = "privilege_escalation"
        user_index = self._choose_attack_user_index(attack_type)
        user = self.users[user_index]
        session_id = self._next_session_id()
        source_ip = user.home_ip

        current = at
        self._schedule_attack_row(
            at=current,
            user_index=user_index,
            attack_type=attack_type,
            action="login",
            status="success",
            source_ip=source_ip,
            session_id=session_id,
            resource="/auth/login",
        )

        sudo_count = self.rng.randint(2, 6)
        for _ in range(sudo_count):
            current += timedelta(seconds=self.rng.randint(2, 8))
            self._schedule_attack_row(
                at=current,
                user_index=user_index,
                attack_type=attack_type,
                action="sudo_exec",
                status="success",
                source_ip=source_ip,
                session_id=session_id,
                resource=self.rng.choice(SUDO_RESOURCES),
            )

        self.attack_campaigns_started[attack_type] += 1

    def _launch_data_exfiltration(self, at: datetime) -> None:
        attack_type = "data_exfiltration"
        user_index = self._choose_attack_user_index(attack_type)
        source_ip = self._random_external_ip()
        session_id = self._next_session_id()

        current = at
        self._schedule_attack_row(
            at=current,
            user_index=user_index,
            attack_type=attack_type,
            action="login",
            status="success",
            source_ip=source_ip,
            session_id=session_id,
            resource="/auth/login",
        )

        download_count = self.rng.randint(10, 24)
        for _ in range(download_count):
            current += timedelta(seconds=self.rng.randint(3, 15))
            self._schedule_attack_row(
                at=current,
                user_index=user_index,
                attack_type=attack_type,
                action="file_download",
                status="success",
                source_ip=source_ip,
                session_id=session_id,
                resource=self.rng.choice(FILE_RESOURCES),
            )

        self.attack_campaigns_started[attack_type] += 1

    def _chain_step_brute_force_entry(
        self,
        at: datetime,
        user_index: int,
        attacker_ip: str,
        session_id: str,
    ) -> datetime:
        """Failed-login burst that succeeds -- establishes the compromised
        session. Used only when brute_force is the randomly-chosen first
        step of the chain."""
        attack_type = CHAINED_ATTACK_TYPE
        fail_count = self.rng.randint(10, 18)
        current = at
        for _ in range(fail_count):
            self._schedule_attack_row(
                at=current,
                user_index=user_index,
                attack_type=attack_type,
                action="login",
                status="failure",
                source_ip=attacker_ip,
                session_id=session_id,
                resource="/auth/login",
            )
            current += timedelta(seconds=self.rng.randint(4, 10))

        current += timedelta(seconds=self.rng.randint(2, 6))
        self._schedule_attack_row(
            at=current,
            user_index=user_index,
            attack_type=attack_type,
            action="login",
            status="success",
            source_ip=attacker_ip,
            session_id=session_id,
            resource="/auth/login",
        )
        return current + timedelta(seconds=self.rng.randint(2, 6))

    def _chain_step_lateral_movement(
        self,
        at: datetime,
        user_index: int,
        attacker_ip: str,
        session_id: str,
    ) -> datetime:
        attack_type = CHAINED_ATTACK_TYPE
        current = at
        target_count = self.rng.randint(5, 10)
        targets = set()
        while len(targets) < target_count:
            targets.add(self._random_internal_ip())

        for target in targets:
            current += timedelta(seconds=self.rng.randint(8, 40))
            self._schedule_attack_row(
                at=current,
                user_index=user_index,
                attack_type=attack_type,
                action="ssh_connect",
                status="success",
                source_ip=attacker_ip,
                session_id=session_id,
                resource=target,
            )
        return current

    def _chain_step_privilege_escalation(
        self,
        at: datetime,
        user_index: int,
        attacker_ip: str,
        session_id: str,
    ) -> datetime:
        attack_type = CHAINED_ATTACK_TYPE
        current = at
        sudo_count = self.rng.randint(2, 6)
        for _ in range(sudo_count):
            current += timedelta(seconds=self.rng.randint(2, 8))
            self._schedule_attack_row(
                at=current,
                user_index=user_index,
                attack_type=attack_type,
                action="sudo_exec",
                status="success",
                source_ip=attacker_ip,
                session_id=session_id,
                resource=self.rng.choice(SUDO_RESOURCES),
            )
        return current

    def _chain_step_data_exfiltration(
        self,
        at: datetime,
        user_index: int,
        attacker_ip: str,
        session_id: str,
    ) -> datetime:
        attack_type = CHAINED_ATTACK_TYPE
        current = at
        download_count = self.rng.randint(10, 16)
        for _ in range(download_count):
            current += timedelta(seconds=self.rng.randint(3, 12))
            self._schedule_attack_row(
                at=current,
                user_index=user_index,
                attack_type=attack_type,
                action="file_download",
                status="success",
                source_ip=attacker_ip,
                session_id=session_id,
                resource=self.rng.choice(FILE_RESOURCES),
            )
        return current

    def _launch_chained_attack(self, at: datetime) -> None:
        """
        Emits a single causally-chained compromise: two attack steps,
        randomly chosen, tied together in one session so Tier 3 causal
        correlation has a compound incident to find.

          - If the randomly-chosen first step is brute_force, that burst
            of failed logins followed by a success *is* step 1 (brute
            force counts as one of the two chained attacks), and a
            second, distinct attack type is chosen to run its downstream
            activity in the session that brute force just compromised.
          - If the first step is anything else, an explicit successful
            login is emitted first (there's no brute-force burst to
            establish the session), then that attack's downstream
            activity runs, followed by a second, distinct attack type's
            downstream activity -- two attacks chained back to back in
            the same session.

        Exactly one of these chains is scheduled per engine run.
        """
        attack_type = CHAINED_ATTACK_TYPE

        downstream_steps = {
            "lateral_movement": self._chain_step_lateral_movement,
            "privilege_escalation": self._chain_step_privilege_escalation,
            "data_exfiltration": self._chain_step_data_exfiltration,
        }

        # Decide the entire two-leg sequence up front, before touching user
        # selection. This is what lets us pick a user that satisfies
        # whichever attack types actually end up in the chain, regardless
        # of which leg (first or second) they land on.
        first_attack = self.rng.choice(ATTACK_TYPES)
        if first_attack == "brute_force":
            # brute force IS the first leg, so it can't also be the second;
            # since it isn't a key in downstream_steps there's nothing more
            # to exclude here.
            second_attack = self.rng.choice(list(downstream_steps))
        else:
            # Exclude first_attack so the same attack type never occupies
            # both legs of one chain -- e.g. if the first leg is already
            # privilege_escalation, the second leg cannot be too.
            remaining = [t for t in downstream_steps if t != first_attack]
            second_attack = self.rng.choice(remaining)
        assert second_attack != first_attack

        # If privilege escalation shows up on either leg, the user needs to
        # be picked the same way a standalone privilege_escalation attack
        # would be (no prior legitimate sudo history) -- otherwise
        # detection logic keyed on "first-time sudo use" will miss it.
        # Falls back to the ordinary unfiltered chained-attack selection
        # when neither leg is privilege escalation.
        selection_type = (
            "privilege_escalation"
            if "privilege_escalation" in (first_attack, second_attack)
            else attack_type
        )
        user_index = self._choose_attack_user_index(selection_type)
        attacker_ip = self._random_external_ip()
        session_id = self._next_session_id()

        current = at

        if first_attack == "brute_force":
            # brute force IS the first of the two chained attacks.
            current = self._chain_step_brute_force_entry(
                at=current,
                user_index=user_index,
                attacker_ip=attacker_ip,
                session_id=session_id,
            )
        else:
            # rng didn't choose brute force first: establish the session
            # with an explicit successful login, then run the first
            # attack's downstream activity.
            self._schedule_attack_row(
                at=current,
                user_index=user_index,
                attack_type=attack_type,
                action="login",
                status="success",
                source_ip=attacker_ip,
                session_id=session_id,
                resource="/auth/login",
            )
            current += timedelta(seconds=self.rng.randint(2, 6))
            current = downstream_steps[first_attack](
                at=current,
                user_index=user_index,
                attacker_ip=attacker_ip,
                session_id=session_id,
            )

        current += timedelta(seconds=self.rng.randint(3, 10))
        downstream_steps[second_attack](
            at=current,
            user_index=user_index,
            attacker_ip=attacker_ip,
            session_id=session_id,
        )

        self.attack_campaigns_started[attack_type] += 1

    def _handle_attack_launch(self, event: ScheduledEvent) -> None:
        attack_type = event.payload["attack_type"]
        if attack_type == "brute_force":
            self._launch_brute_force(event.time)
            return
        if attack_type == "lateral_movement":
            self._launch_lateral_movement(event.time)
            return
        if attack_type == "privilege_escalation":
            self._launch_privilege_escalation(event.time)
            return
        if attack_type == "data_exfiltration":
            self._launch_data_exfiltration(event.time)
            return
        if attack_type == CHAINED_ATTACK_TYPE:
            self._launch_chained_attack(event.time)
            return
        raise ValueError(f"Unsupported attack type: {attack_type}")

    def _handle_attack_row(self, event: ScheduledEvent) -> None:
        user = self.users[event.user_index]
        payload = event.payload
        self._emit_log(
            at=event.time,
            user=user,
            action=payload["action"],
            status=payload["status"],
            resource=payload["resource"],
            source_ip=payload["source_ip"],
            session_id=payload["session_id"],
            is_attack=True,
            attack_type=payload["attack_type"],
        )
        if payload["action"] == "sudo_exec":
            user.prior_sudo_exec += 1
        self._pending_attack_rows = max(0, self._pending_attack_rows - 1)

    def _process_event(self, event: ScheduledEvent) -> None:
        if event.kind == "profile_session_arrival":
            self._handle_profile_session_arrival(event)
            return
        if event.kind == "session_start":
            self._handle_session_start(event)
            return
        if event.kind == "session_action":
            self._handle_session_action(event)
            return
        if event.kind == "session_end":
            self._handle_session_end(event)
            return
        if event.kind == "launch_attack":
            self._handle_attack_launch(event)
            return
        if event.kind == "emit_attack_row":
            self._handle_attack_row(event)
            return
        raise ValueError(f"Unexpected event kind: {event.kind}")

    def run(self) -> List[Dict[str, str]]:
        self.logs = []
        self._heap = []
        self._event_sequence = 0
        self._event_counter = 0
        self._attack_counter = 0
        self._session_counter = 0
        self._pending_attack_rows = 0
        self.attack_types_seen = set()
        self.attack_campaigns_started = Counter()

        # Reset mutable user state for repeatable runs.
        for user in self.users:
            user.prior_sudo_exec = 0
            user.active_session_id = None
            user.active_source_ip = None

        self._bootstrap_events()

        while self._heap:
            done_by_size = len(self.logs) >= self.log_length_limit
            done_by_attacks = self._required_attacks_complete()
            if done_by_size and done_by_attacks:
                break

            event = heapq.heappop(self._heap)
            self._process_event(event)

        return [asdict(log) for log in self.logs]

    def summarize(self, rows: Optional[List[Dict[str, str]]] = None) -> Dict[str, Any]:
        records = rows if rows is not None else [asdict(log) for log in self.logs]
        schema_errors = self.validate_schema(records)

        parsed = [
            {
                **record,
                "_ts": datetime.strptime(record["timestamp"], "%Y-%m-%dT%H:%M:%SZ"),
                "_is_attack": record["event_id"].startswith("ATK-"),
            }
            for record in records
        ]
        parsed.sort(key=lambda row: row["_ts"])

        brute_force_detected = False
        failures_by_ip: Dict[str, deque] = defaultdict(deque)
        for row in parsed:
            if row["action"] == "login" and row["status"] == "failure":
                failures = failures_by_ip[row["source_ip"]]
                failures.append(row["_ts"])
                while failures and (row["_ts"] - failures[0]) > timedelta(minutes=5):
                    failures.popleft()
            if row["action"] == "login" and row["status"] == "success":
                failures = failures_by_ip[row["source_ip"]]
                if len(failures) >= 10 and (row["_ts"] - failures[0]) <= timedelta(minutes=5):
                    brute_force_detected = True

        lateral_detected = False
        ssh_targets_by_session: Dict[str, set] = defaultdict(set)
        for row in parsed:
            if row["action"] == "ssh_connect" and row["resource"].startswith("10.0."):
                ssh_targets_by_session[row["session_id"]].add(row["resource"])
                if len(ssh_targets_by_session[row["session_id"]]) >= 5:
                    lateral_detected = True

        priv_esc_detected = False
        sudo_count_by_session: Dict[str, int] = defaultdict(int)
        for row in parsed:
            if row["action"] == "sudo_exec":
                sudo_count_by_session[row["session_id"]] += 1
                if sudo_count_by_session[row["session_id"]] >= 2:
                    priv_esc_detected = True

        exfil_detected = False
        exfil_count: Dict[str, int] = defaultdict(int)
        for row in parsed:
            if (
                row["action"] == "file_download"
                and not row["source_ip"].startswith("10.0.")
            ):
                exfil_count[row["session_id"]] += 1
                if exfil_count[row["session_id"]] >= 10:
                    exfil_detected = True

        causal_chain = self._detect_causal_chain(parsed)

        return {
            "total_rows": len(records),
            "attack_rows": sum(1 for row in records if row["event_id"].startswith("ATK-")),
            "attack_type_counts": dict(
                Counter(row.get("attack_type", "missing") for row in records)
            ),
            "schema_error_count": len(schema_errors),
            "schema_errors_preview": schema_errors[:10],
            "ioc_presence": {
                "brute_force": brute_force_detected,
                "lateral_movement": lateral_detected,
                "privilege_escalation": priv_esc_detected,
                "data_exfiltration": exfil_detected,
                "causal_chain": causal_chain is not None,
            },
            "causal_chain_detail": causal_chain,
            "attack_types_seen": sorted(
                {
                    row.get("attack_type", "")
                    for row in records
                    if row.get("attack_type") in ATTACK_TYPES
                    or row.get("attack_type") == CHAINED_ATTACK_TYPE
                }
            ),
            "attack_counts_requested": dict(self.attack_counts),
            "attack_campaigns_started": dict(self.attack_campaigns_started),
        }

    def _detect_causal_chain(
        self, parsed_rows: List[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        """
        Mirrors the orchestrator's Tier 3 causal-correlation logic: a
        brute-force burst of failures on one source IP, a successful login
        from that same IP within a 30 minute window, and downstream
        privileged/sensitive actions inside the session that login minted.
        Returns detail about the chain if found, else None.
        """
        failures_by_ip: Dict[str, List[datetime]] = defaultdict(list)
        for row in parsed_rows:
            if row["action"] == "login" and row["status"] == "failure":
                failures_by_ip[row["source_ip"]].append(row["_ts"])

        for row in parsed_rows:
            if row["action"] != "login" or row["status"] != "success":
                continue
            ip = row["source_ip"]
            prior_failures = [
                ts
                for ts in failures_by_ip.get(ip, [])
                if ts <= row["_ts"] and (row["_ts"] - ts) <= timedelta(minutes=30)
            ]
            if len(prior_failures) < 10:
                continue

            downstream = [
                r
                for r in parsed_rows
                if r["session_id"] == row["session_id"]
                and r["action"] in ("file_download", "sudo_exec")
                and r["_ts"] >= row["_ts"]
            ]
            if not downstream:
                continue

            return {
                "source_ip": ip,
                "user_id": row["user_id"],
                "chained_session_id": row["session_id"],
                "brute_force_failure_count": len(prior_failures),
                "downstream_action_count": len(downstream),
                "narrative": (
                    f"Brute-force from {ip} succeeded against {row['user_id']}, "
                    f"followed by {len(downstream)} privileged/sensitive actions."
                ),
            }
        return None

    def validate_schema(self, rows: List[Dict[str, str]]) -> List[str]:
        errors: List[str] = []
        required_fields = LOG_FIELDS

        for idx, row in enumerate(rows):
            missing = [field for field in required_fields if field not in row]
            if missing:
                errors.append(f"row {idx}: missing fields {missing}")
                continue

            try:
                datetime.strptime(row["timestamp"], "%Y-%m-%dT%H:%M:%SZ")
            except ValueError:
                errors.append(f"row {idx}: invalid timestamp {row['timestamp']}")

            if not (row["event_id"].startswith("EVT-") or row["event_id"].startswith("ATK-")):
                errors.append(f"row {idx}: invalid event_id prefix {row['event_id']}")

            octets = row["source_ip"].split(".")
            if len(octets) != 4 or any((not part.isdigit()) for part in octets):
                errors.append(f"row {idx}: invalid source_ip {row['source_ip']}")
            else:
                nums = [int(part) for part in octets]
                if any(part < 0 or part > 255 for part in nums):
                    errors.append(f"row {idx}: invalid source_ip range {row['source_ip']}")

            if row["action"] not in ACTIONS:
                errors.append(f"row {idx}: invalid action {row['action']}")

            if row["status"] not in STATUS_VALUES:
                errors.append(f"row {idx}: invalid status {row['status']}")

            if row["attack_type"] not in ATTACK_TYPE_VALUES:
                errors.append(f"row {idx}: invalid attack_type {row['attack_type']}")

            event_is_attack = row["event_id"].startswith("ATK-")
            if event_is_attack and row["attack_type"] == "benign":
                errors.append(f"row {idx}: attack event has benign attack_type")
            if not event_is_attack and row["attack_type"] != "benign":
                errors.append(f"row {idx}: benign event has attack_type {row['attack_type']}")

            if row["seniority"] not in SENIORITIES:
                errors.append(f"row {idx}: invalid seniority {row['seniority']}")

            if row["department"] not in DEPARTMENTS:
                errors.append(f"row {idx}: invalid department {row['department']}")

            if "_" not in row["user_id"] or not row["user_id"].startswith("u"):
                errors.append(f"row {idx}: invalid user_id format {row['user_id']}")
            else:
                user_parts = row["user_id"].split("_", 1)
                if len(user_parts) != 2 or user_parts[1] not in DEPARTMENTS.values():
                    errors.append(f"row {idx}: invalid user_id dept suffix {row['user_id']}")

        event_ids = [row["event_id"] for row in rows if "event_id" in row]
        if len(event_ids) != len(set(event_ids)):
            errors.append("event_id values are not unique")

        return errors

    def make_run_id(self) -> str:
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        return f"run_{ts}_{self.rng.randint(1000, 9999)}"

    def traffic_metadata(self) -> Dict[str, Any]:
        metadata: Dict[str, Any] = {
            "traffic_mode": self.traffic_mode,
            "traffic_window": self.traffic_window,
            "traffic_profile_source": None,
            "effective_traffic_profile": None,
        }
        if self.traffic_profile is not None:
            metadata["traffic_profile_source"] = self.traffic_profile.source
            metadata["effective_traffic_profile"] = self.traffic_profile.to_mapping()
        return metadata

    def attack_metadata(self) -> Dict[str, Any]:
        return {
            "attack_counts_requested": dict(self.attack_counts),
            "attack_campaigns_started": dict(self.attack_campaigns_started),
        }

    def export_csv(self, rows: List[Dict[str, str]], path: str | Path) -> str:
        output_path = Path(path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        if not rows:
            output_path.write_text("", encoding="utf-8")
            return str(output_path)

        fieldnames = list(rows[0].keys())
        with output_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        return str(output_path)

    def export_jsonl(self, rows: List[Dict[str, str]], path: str | Path) -> str:
        output_path = Path(path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with output_path.open("w", encoding="utf-8") as handle:
            for row in rows:
                handle.write(json.dumps(row, separators=(",", ":")))
                handle.write("\n")
        return str(output_path)

    def export_artifacts(
        self,
        rows: List[Dict[str, str]],
        output_dir: str | Path = "db_sim/output",
        run_id: Optional[str] = None,
        prefix: str = "chaos_log",
        write_csv: bool = True,
        write_jsonl: bool = True,
        write_summary: bool = True,
        archive_output: bool = False,
    ) -> Dict[str, str]:
        export_run_id = run_id or self.make_run_id()
        output_root = Path(output_dir)
        output_root.mkdir(parents=True, exist_ok=True)
        filename_stem = (
            f"{prefix}_{export_run_id}" if archive_output else f"{prefix}_latest"
        )

        written: Dict[str, str] = {"run_id": export_run_id}
        if write_csv:
            csv_path = output_root / f"{filename_stem}.csv"
            written["csv"] = self.export_csv(rows, csv_path)
        if write_jsonl:
            jsonl_path = output_root / f"{filename_stem}.jsonl"
            written["jsonl"] = self.export_jsonl(rows, jsonl_path)
        if write_summary:
            summary_path = output_root / f"{filename_stem}.summary.json"
            summary_payload = {
                "run_id": export_run_id,
                "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                **self.traffic_metadata(),
                **self.attack_metadata(),
                "summary": self.summarize(rows),
            }
            summary_path.write_text(json.dumps(summary_payload, indent=2), encoding="utf-8")
            written["summary"] = str(summary_path)
        return written

    def push_to_supabase(
        self,
        rows: List[Dict[str, str]],
        run_id: Optional[str] = None,
        connection_url: Optional[str] = None,
        table_name: Optional[str] = None,
        schema: Optional[str] = None,
        append: bool = False,
        replace_run: Optional[bool] = None,
    ) -> Dict[str, Any]:
        if replace_run is not None:
            append = not replace_run

        # run_id is intentionally not written to Supabase in the V1 table shape.
        _ = run_id

        db_url = connection_url or os.environ.get("SUPABASE_DB_URL")
        if not db_url:
            raise ValueError("Missing SUPABASE_DB_URL environment variable.")

        target_table = table_name or os.environ.get("SUPABASE_TABLE", "Dummy_Data")
        target_schema = schema or os.environ.get("SUPABASE_SCHEMA", "public")

        try:
            import psycopg
            from psycopg import sql
        except ImportError as exc:
            raise RuntimeError(
                "psycopg is required for Supabase push. Install with: pip install psycopg[binary]"
            ) from exc

        insert_rows = [tuple(row[field] for field in LOG_FIELDS) for row in rows]

        with psycopg.connect(db_url) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    sql.SQL(
                        """
                        CREATE TABLE IF NOT EXISTS {}.{} (
                            timestamp TEXT,
                            event_id TEXT,
                            source_ip TEXT,
                            user_id TEXT,
                            department TEXT,
                            seniority TEXT,
                            action TEXT,
                            resource TEXT,
                            status TEXT,
                            session_id TEXT,
                            attack_type TEXT
                        )
                        """
                    ).format(sql.Identifier(target_schema), sql.Identifier(target_table))
                )
                cursor.execute(
                    sql.SQL(
                        "ALTER TABLE {}.{} ADD COLUMN IF NOT EXISTS attack_type TEXT"
                    ).format(sql.Identifier(target_schema), sql.Identifier(target_table))
                )

                if not append:
                    cursor.execute(
                        sql.SQL("DELETE FROM {}.{}").format(
                            sql.Identifier(target_schema), sql.Identifier(target_table)
                        )
                    )

                if insert_rows:
                    cursor.executemany(
                        sql.SQL(
                            """
                            INSERT INTO {}.{} (
                                timestamp, event_id, source_ip, user_id, department,
                                seniority, action, resource, status, session_id,
                                attack_type
                            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                            """
                        ).format(sql.Identifier(target_schema), sql.Identifier(target_table)),
                        insert_rows,
                    )

            connection.commit()

        return {
            "inserted_rows": len(insert_rows),
            "table": f"{target_schema}.{target_table}",
            "mode": "append" if append else "replace",
        }

    def run_pipeline(
        self,
        output_dir: str | Path = "db_sim/output",
        run_id: Optional[str] = None,
        export_csv: bool = True,
        export_jsonl: bool = True,
        export_summary: bool = True,
        archive_output: bool = False,
        push_supabase: bool = False,
        append_supabase: bool = False,
        replace_run: Optional[bool] = None,
        supabase_table: Optional[str] = None,
        supabase_schema: Optional[str] = None,
    ) -> Dict[str, Any]:
        rows = self.run()
        effective_run_id = run_id or self.make_run_id()
        summary = self.summarize(rows)

        exports = self.export_artifacts(
            rows=rows,
            output_dir=output_dir,
            run_id=effective_run_id,
            write_csv=export_csv,
            write_jsonl=export_jsonl,
            write_summary=export_summary,
            archive_output=archive_output,
        )

        pushed = None
        if push_supabase:
            append_db_rows = append_supabase
            if replace_run is not None:
                append_db_rows = not replace_run
            pushed = self.push_to_supabase(
                rows=rows,
                run_id=effective_run_id,
                table_name=supabase_table,
                schema=supabase_schema,
                append=append_db_rows,
            )

        return {
            "run_id": effective_run_id,
            "summary": summary,
            "traffic": self.traffic_metadata(),
            "attacks": self.attack_metadata(),
            "exports": exports,
            "supabase": pushed,
        }


def _parse_attack_count_arg(value: str) -> Tuple[str, int]:
    if "=" not in value:
        raise argparse.ArgumentTypeError(
            "attack count must use TYPE=COUNT, for example brute_force=3"
        )

    attack_type, raw_count = value.split("=", 1)
    attack_type = attack_type.strip()
    raw_count = raw_count.strip()

    if attack_type not in ATTACK_TYPES:
        valid = ", ".join(ATTACK_TYPES)
        raise argparse.ArgumentTypeError(
            f"unknown attack type {attack_type!r}; expected one of: {valid}"
        )

    try:
        count = int(raw_count)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"attack count for {attack_type} must be an integer"
        ) from exc

    if count < 0:
        raise argparse.ArgumentTypeError(
            f"attack count for {attack_type} cannot be negative"
        )

    return attack_type, count


def _attack_counts_from_cli(
    values: Optional[List[Tuple[str, int]]],
) -> Optional[Dict[str, int]]:
    if not values:
        return None
    return {attack_type: count for attack_type, count in values}


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Chaos Engine generator/export/push pipeline")
    parser.add_argument("--seed", type=int, default=499, help="RNG seed")
    parser.add_argument("--log-length", type=int, default=2300, help="Requested generated rows")
    parser.add_argument("--user-count", type=int, default=140, help="Simulated user count")
    parser.add_argument(
        "--traffic-config",
        default=None,
        help="JSON traffic profile config (default: selected by --traffic-mode)",
    )
    parser.add_argument(
        "--traffic-mode",
        choices=TRAFFIC_MODES,
        default=DEFAULT_TRAFFIC_MODE,
        help="Traffic scheduler: gaussian profile, flat profile, or legacy recurrence",
    )
    parser.add_argument(
        "--traffic-window",
        choices=TRAFFIC_WINDOWS,
        default=DEFAULT_TRAFFIC_WINDOW,
        help="Use workday-only arrivals or continue arrivals across the full cycle",
    )
    parser.add_argument(
        "--legacy-traffic",
        action="store_true",
        help="Deprecated alias for --traffic-mode legacy",
    )
    parser.add_argument(
        "--attack-count",
        action="append",
        default=None,
        type=_parse_attack_count_arg,
        metavar="TYPE=COUNT",
        help=(
            "Set attack campaign count for one type; repeat for multiple types. "
            "COUNT=0 disables that attack type."
        ),
    )
    parser.add_argument("--output-dir", default="db_sim/output", help="Export directory")
    parser.add_argument("--run-id", default=None, help="Override run identifier")
    parser.add_argument("--skip-csv", action="store_true", help="Skip CSV export")
    parser.add_argument("--skip-jsonl", action="store_true", help="Skip JSONL export")
    parser.add_argument("--skip-summary", action="store_true", help="Skip summary JSON export")
    parser.add_argument(
        "--archive-output",
        action="store_true",
        help="Write run-id artifact filenames instead of overwriting chaos_log_latest.*",
    )
    parser.add_argument("--push-supabase", action="store_true", help="Push generated rows to Supabase")
    parser.add_argument(
        "--append-supabase",
        action="store_true",
        help="Append rows to the Supabase target table instead of replacing the active dataset",
    )
    
    parser.add_argument("--supabase-table", default=None, help="Override SUPABASE_TABLE")
    parser.add_argument("--supabase-schema", default=None, help="Override SUPABASE_SCHEMA")
    parser.add_argument("--false-positive", action="store_true", help="Flag for false positive scenarios")
    return parser


if __name__ == "__main__":
    args = _build_parser().parse_args()
    traffic_mode = "legacy" if args.legacy_traffic else args.traffic_mode
    attack_counts = _attack_counts_from_cli(args.attack_count)
    engine = ChaosEngine(
        seed=args.seed,
        log_length=args.log_length,
        user_count=args.user_count,
        attack_counts=attack_counts,
        traffic_config_path=args.traffic_config,
        traffic_mode=traffic_mode,
        traffic_window=args.traffic_window,
    )
    rows = engine.run()
    summary = engine.summarize(rows)
    run_id = args.run_id or engine.make_run_id()

    print("Chaos Engine Complete")
    print(f"Run ID: {run_id}")
    print(f"Traffic mode: {engine.traffic_mode}")
    print(f"Traffic window: {engine.traffic_window}")
    print(f"Attack campaign counts: {json.dumps(engine.attack_counts, sort_keys=True)}")
    print(f"Rows generated: {summary['total_rows']}")
    print(f"Attack rows: {summary['attack_rows']}")
    print(f"Attack types seen: {summary['attack_types_seen']}")
    print(f"IoC presence: {summary['ioc_presence']}")
    print(f"Schema errors: {summary['schema_error_count']}")

    export_result = engine.export_artifacts(
        rows=rows,
        output_dir=args.output_dir,
        run_id=run_id,
        write_csv=not args.skip_csv,
        write_jsonl=not args.skip_jsonl,
        write_summary=not args.skip_summary,
        archive_output=args.archive_output,
    )
    for key, value in export_result.items():
        if key != "run_id":
            print(f"Exported {key}: {value}")

    if args.push_supabase:
        try:
            push_result = engine.push_to_supabase(
                rows=rows,
                run_id=run_id,
                table_name=args.supabase_table,
                schema=args.supabase_schema,
                append=args.append_supabase,
            )
            print(
                f"Pushed to Supabase table {push_result['table']} "
                f"(mode={push_result['mode']}, inserted_rows={push_result['inserted_rows']})"
            )
        except Exception as exc:
            print(f"Supabase push failed: {exc}", file=sys.stderr)
            sys.exit(1)