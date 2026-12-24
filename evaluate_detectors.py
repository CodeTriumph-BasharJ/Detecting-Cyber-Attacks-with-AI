"""
Detector evaluation on the synthetic corpus

The script evaluates the four detectors one-vs-rest and prints:
- `TP`, `FP`, `FN`, `TN`
- precision
- recall
- F1
- MCC
- false positive rate

We calculate precision/recall/F1 to satisfy the SRS requirement, 
while MCC and FPR gives a better view of rule-based detector behavior on an imbalanced synthetic dataset

To run, 
1. generate synthetic dataset with `generate_attack_corpus.py` -- modify instance counts in that file as needed
2. execute the following in the project root: python db_sim/evaluate_detectors.py --corpus db_sim/attack_corpus.jsonl
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Callable


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from classification_tool.app.detectors.brute_force_detector import BruteForceDetector
from classification_tool.app.detectors.data_exfiltration_detector import DataExfiltrationDetector
from classification_tool.app.detectors.lateral_movement_detector import LateralMovementDetector
from classification_tool.app.detectors.privilege_escalation_detector import PrivilegeEscalationDetector


ATTACK_LABELS = (
    "brute_force",
    "data_exfiltration",
    "lateral_movement",
    "privilege_escalation",
)


@dataclass
class ConfusionMatrix:
    tp: int = 0
    fp: int = 0
    fn: int = 0
    tn: int = 0


def load_corpus(path: Path) -> list[dict]:
    if not path.exists():
        raise FileNotFoundError(f"Corpus file not found: {path}")

    if path.suffix.lower() == ".jsonl":
        instances = []
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if line:
                    instances.append(json.loads(line))
        return instances

    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)

    if not isinstance(payload, list):
        raise ValueError("Expected a JSON array of corpus instances")
    return payload


def parse_detector_payload(raw: str) -> dict | None:
    if not raw:
        return None
    payload = raw.split("\n\nEnd of Attack\n\n", 1)[0].strip()
    if not payload:
        return None
    return json.loads(payload)


def build_detector_map() -> dict[str, Callable[[list[dict]], list[str]]]:
    return {
        "brute_force": lambda events: BruteForceDetector().scan(events),
        "data_exfiltration": lambda events: DataExfiltrationDetector().scan(events),
        "lateral_movement": lambda events: LateralMovementDetector().scan(events),
        "privilege_escalation": lambda events: PrivilegeEscalationDetector().scan(events),
    }


def detector_fires(detector_name: str, events: list[dict]) -> bool:
    detector = build_detector_map()[detector_name]
    return len(detector(events)) > 0


def evaluate_detector(corpus: list[dict], detector_name: str) -> ConfusionMatrix:
    matrix = ConfusionMatrix()

    for instance in corpus:
        label = instance["label"]
        events = instance["events"]
        predicted = detector_fires(detector_name, events)
        actual = label == detector_name

        if actual and predicted:
            matrix.tp += 1
        elif actual and not predicted:
            matrix.fn += 1
        elif not actual and predicted:
            matrix.fp += 1
        else:
            matrix.tn += 1

    return matrix


def precision(matrix: ConfusionMatrix) -> float:
    denominator = matrix.tp + matrix.fp
    return matrix.tp / denominator if denominator else 0.0


def recall(matrix: ConfusionMatrix) -> float:
    denominator = matrix.tp + matrix.fn
    return matrix.tp / denominator if denominator else 0.0


def f1_score(matrix: ConfusionMatrix) -> float:
    p = precision(matrix)
    r = recall(matrix)
    denominator = p + r
    return (2 * p * r / denominator) if denominator else 0.0


def false_positive_rate(matrix: ConfusionMatrix) -> float:
    denominator = matrix.fp + matrix.tn
    return matrix.fp / denominator if denominator else 0.0


def matthews_correlation_coefficient(matrix: ConfusionMatrix) -> float:
    numerator = (matrix.tp * matrix.tn) - (matrix.fp * matrix.fn)
    denominator = math.sqrt(
        (matrix.tp + matrix.fp)
        * (matrix.tp + matrix.fn)
        * (matrix.tn + matrix.fp)
        * (matrix.tn + matrix.fn)
    )
    return numerator / denominator if denominator else 0.0


def format_percentage(value: float) -> str:
    return f"{value:.3f}"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate the four ACIRO attack detectors on a labeled synthetic corpus.",
    )
    parser.add_argument(
        "--corpus",
        type=Path,
        default=Path(__file__).with_name("attack_corpus.jsonl"),
        help="Path to the labeled corpus file (.jsonl or .json).",
    )
    args = parser.parse_args()

    corpus = load_corpus(args.corpus)
    labels = Counter(instance["label"] for instance in corpus)

    print(f"Loaded {len(corpus)} labeled instances from {args.corpus}")
    print(f"Label distribution: {dict(labels)}")
    print()

    for detector_name in ATTACK_LABELS:
        matrix = evaluate_detector(corpus, detector_name)
        p = precision(matrix)
        r = recall(matrix)
        f1 = f1_score(matrix)
        mcc = matthews_correlation_coefficient(matrix)
        fpr = false_positive_rate(matrix)

        print(detector_name.upper())
        print(f"  TP={matrix.tp} FP={matrix.fp} FN={matrix.fn} TN={matrix.tn}")
        print(f"  Precision: {format_percentage(p)}")
        print(f"  Recall:    {format_percentage(r)}")
        print(f"  F1:        {format_percentage(f1)}")
        print(f"  MCC:       {format_percentage(mcc)}")
        print(f"  FPR:       {format_percentage(fpr)}")
        print()


if __name__ == "__main__":
    main()