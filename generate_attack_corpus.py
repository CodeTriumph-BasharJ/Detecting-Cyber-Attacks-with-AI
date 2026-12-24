import json
import random
from pathlib import Path

from chaos_engine import ChaosEngine

CHAOS_ENGINE_VERSION = 2
ALLOWED_LABELS = {"brute_force", "lateral_movement", "privilege_escalation", "data_exfiltration", "benign_class"}


def _build_engine(benign_count_range: tuple, attack_label: str) -> ChaosEngine:
    """Build a ChaosEngine configured for a single labeled corpus instance."""

    benign_min, benign_max = benign_count_range
    log_length = random.randint(benign_min, benign_max)
    attack_counts = {attack: 0 for attack in ALLOWED_LABELS if attack != "benign_class"}
    if attack_label != "benign_class":
        attack_counts[attack_label] = 1

    return ChaosEngine(
        log_length=log_length,
        attack_counts=attack_counts,
    )

def _validate_inputs(benign_count_range: tuple, instance_counts: dict, output_format: str) -> None:
    """Validate inputs for attack corpus generation.

    Args:
        benign_count_range: Tuple of (min, max) benign event counts.
        instance_counts: Mapping of attack label to number of instances.
        output_format: Output format, either "json" or "jsonl".

    Raises:
        ValueError: If benign_count_range is not a length-2 tuple of ints
            with min <= max.
        ValueError: If instance_counts is empty, not a dict, has unknown
            labels, or has negative counts.
        ValueError: If output_format is not "json" or "jsonl".
    """

    if not (isinstance(benign_count_range, tuple) and len(benign_count_range) == 2):
        raise ValueError("benign_count_range must be a tuple of (min, max)")
    
    min_benign, max_benign = benign_count_range
    if not (isinstance(min_benign, int) and isinstance(max_benign, int) and min_benign <= max_benign):
        raise ValueError("benign_count_range values must be ints with min <= max")
    
    if not isinstance(instance_counts, dict) or not instance_counts:
        raise ValueError("instance_counts must be a non-empty dict")
    
    unknown_attacks = set(instance_counts.keys()) - ALLOWED_LABELS
    if unknown_attacks:
        raise ValueError(f"Unknown attack labels: {sorted(unknown_attacks)}")
    
    for attack, count in instance_counts.items():
        if not isinstance(count, int) or count < 0:
            raise ValueError(f"instance_counts[{attack}] must be a non-negative int")
    
    if output_format not in {"json", "jsonl"}:
        raise ValueError("output_format must be 'json' or 'jsonl'")

def generate_attack_corpus(benign_count_range: tuple = (150, 151),
                           instance_counts: dict = {"brute_force": 13,
                                                    "lateral_movement": 13,
                                                    "privilege_escalation": 13,
                                                    "data_exfiltration": 13,
                                                    "benign_class": 13},
                           output_file: str | None = None,
                           output_format: str = "jsonl") -> list:
    """Generate a labeled attack corpus from ChaosEngine outputs.

    Each instance contains an id, label, events list (dicts), and metadata.

    Args:
        benign_count_range: Tuple of (min, max) benign event counts.
        instance_counts: Mapping of attack label to number of instances.
        output_file: Base output file path without extension. If None, no
            file is written.
        output_format: Output format, either "json" or "jsonl".

    Returns:
        A list of instance dictionaries with keys: id, label, events, metadata.

    Raises:
        ValueError: If inputs fail validation in _validate_inputs.
    """

    _validate_inputs(benign_count_range, instance_counts, output_format)

    output_path = None
    if output_file:
        suffix = ".jsonl" if output_format == "jsonl" else ".json"
        output_path = Path(output_file).with_suffix(suffix)

    # to store labeled attack instances
    attack_corpus = []

    # open file handle if jsonl chosen
    jsonl_handle = None
    if output_path and output_format == "jsonl":
        jsonl_handle = output_path.open("w", encoding="utf-8")
    
    try:
        for attack, count in instance_counts.items():
            for i in range(count):
                # build a fresh engine per instance so each corpus item stays independent
                chaos_object = _build_engine(benign_count_range, attack)

                # run chaos engine and generate attack instance
                events = chaos_object.run()
                instance_dict = {"id": f"{attack}_{i}",
                                 "label": attack,
                                 "events": events,
                                 "metadata": {"generated_from": "chaos_engine", "version": CHAOS_ENGINE_VERSION}}

                # append to attack instance list
                attack_corpus.append(instance_dict)

                # write to jsonl if applicable
                if jsonl_handle:
                    jsonl_handle.write(json.dumps(instance_dict, ensure_ascii=False) + "\n")

        # write to json if applicable
        if output_path and output_format == "json":
            with output_path.open("w", encoding="utf-8") as f:
                json.dump(attack_corpus, f, ensure_ascii=False, indent=2)

    finally:
        # close file handle
        if jsonl_handle:
            jsonl_handle.close()

    return attack_corpus

if __name__ == "__main__":
    instance_counts = {"brute_force": 13,
                    "lateral_movement": 13,
                    "privilege_escalation": 13,
                    "data_exfiltration": 13,
                    "benign_class": 13}
    corpus_test = generate_attack_corpus(benign_count_range=(150, 151), instance_counts=instance_counts, output_file="attack_corpus", output_format="jsonl")
