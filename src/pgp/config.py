"""PGP-0 configuration loader (draft v0.1).

Loads the four YAML files under ``configs/pgp-0/`` and checks that they agree
with each other (protocol version, conditions, ids). All values are draft until
the day-14 freeze.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from .paths import config_dir

CONFIG_FILES = {
    "protocol": "protocol.v0.1.yaml",
    "tasks": "tasks.v0.1.yaml",
    "perturbations": "perturbations.v0.1.yaml",
    "failure_taxonomy": "failure-taxonomy.v0.1.yaml",
}


class ConfigError(ValueError):
    """Raised when a PGP-0 config file is missing fields or inconsistent."""


@dataclass(frozen=True)
class Task:
    id: str
    name: str
    success_criterion: str
    time_budget_s: float
    status: str


@dataclass(frozen=True)
class Perturbation:
    id: str
    name: str
    sim: str
    hardware: str


@dataclass(frozen=True)
class FailureLabel:
    id: str
    definition: str
    typical_trigger: str


@dataclass(frozen=True)
class PolicySpec:
    id: str
    name: str
    role: str
    language_input: bool


@dataclass(frozen=True)
class ProtocolConfig:
    protocol_version: str
    status: str
    freeze_target: str
    tasks: tuple[Task, ...]
    perturbations: tuple[Perturbation, ...]
    failure_labels: tuple[FailureLabel, ...]
    policies: tuple[PolicySpec, ...]
    conditions: tuple[str, ...]
    hardware_trial_minimum: int
    sim_trial_minimum: int
    time_budget_s: float
    p5_na_for_policies: tuple[str, ...]
    source_doc: str

    def task_ids(self) -> tuple[str, ...]:
        return tuple(t.id for t in self.tasks)

    def perturbation_ids(self) -> tuple[str, ...]:
        return tuple(p.id for p in self.perturbations)

    def failure_label_ids(self) -> tuple[str, ...]:
        return tuple(label.id for label in self.failure_labels)

    def policy_ids(self) -> tuple[str, ...]:
        return tuple(p.id for p in self.policies)

    def task(self, task_id: str) -> Task:
        for task in self.tasks:
            if task.id == task_id:
                return task
        raise KeyError(f"unknown task_id: {task_id!r}")

    def perturbation(self, condition: str) -> Perturbation:
        for perturbation in self.perturbations:
            if perturbation.id == condition:
                return perturbation
        raise KeyError(f"unknown perturbation condition: {condition!r}")


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise ConfigError(f"config file not found: {path}")
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:  # pragma: no cover - defensive
        raise ConfigError(f"invalid YAML in {path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise ConfigError(f"expected a mapping at the top level of {path}")
    return raw


def _req_str(mapping: dict[str, Any], key: str, where: str) -> str:
    value = mapping.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{where}: {key!r} must be a non-empty string")
    return value


def _req_number(mapping: dict[str, Any], key: str, where: str) -> float:
    value = mapping.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        raise ConfigError(f"{where}: {key!r} must be a positive number")
    return float(value)


def _parse_tasks(raw: dict[str, Any]) -> tuple[Task, ...]:
    items = raw.get("tasks")
    if not isinstance(items, list) or not items:
        raise ConfigError("tasks.v0.1.yaml: 'tasks' must be a non-empty list")
    tasks: list[Task] = []
    for index, item in enumerate(items):
        where = f"tasks[{index}]"
        if not isinstance(item, dict):
            raise ConfigError(f"{where}: expected a mapping")
        tasks.append(
            Task(
                id=_req_str(item, "id", where),
                name=_req_str(item, "name", where),
                success_criterion=_req_str(item, "success_criterion", where),
                time_budget_s=_req_number(item, "time_budget_s", where),
                status=_req_str(item, "status", where),
            )
        )
    _require_unique([t.id for t in tasks], "task ids")
    return tuple(tasks)


def _parse_perturbations(raw: dict[str, Any]) -> tuple[Perturbation, ...]:
    items = raw.get("perturbations")
    if not isinstance(items, list) or not items:
        raise ConfigError("perturbations.v0.1.yaml: 'perturbations' must be a non-empty list")
    perturbations: list[Perturbation] = []
    for index, item in enumerate(items):
        where = f"perturbations[{index}]"
        if not isinstance(item, dict):
            raise ConfigError(f"{where}: expected a mapping")
        perturbations.append(
            Perturbation(
                id=_req_str(item, "id", where),
                name=_req_str(item, "name", where),
                sim=_req_str(item, "sim", where),
                hardware=_req_str(item, "hardware", where),
            )
        )
    _require_unique([p.id for p in perturbations], "perturbation ids")
    return tuple(perturbations)


def _parse_failure_labels(raw: dict[str, Any]) -> tuple[FailureLabel, ...]:
    items = raw.get("labels")
    if not isinstance(items, list) or not items:
        raise ConfigError("failure-taxonomy.v0.1.yaml: 'labels' must be a non-empty list")
    labels: list[FailureLabel] = []
    for index, item in enumerate(items):
        where = f"labels[{index}]"
        if not isinstance(item, dict):
            raise ConfigError(f"{where}: expected a mapping")
        labels.append(
            FailureLabel(
                id=_req_str(item, "id", where),
                definition=_req_str(item, "definition", where),
                typical_trigger=_req_str(item, "typical_trigger", where),
            )
        )
    _require_unique([label.id for label in labels], "failure label ids")
    return tuple(labels)


def _parse_policies(raw: dict[str, Any]) -> tuple[PolicySpec, ...]:
    items = raw.get("policies")
    if not isinstance(items, list) or not items:
        raise ConfigError("protocol.v0.1.yaml: 'policies' must be a non-empty list")
    policies: list[PolicySpec] = []
    for index, item in enumerate(items):
        where = f"policies[{index}]"
        if not isinstance(item, dict):
            raise ConfigError(f"{where}: expected a mapping")
        language_input = item.get("language_input")
        if not isinstance(language_input, bool):
            raise ConfigError(f"{where}: 'language_input' must be a boolean")
        policies.append(
            PolicySpec(
                id=_req_str(item, "id", where),
                name=_req_str(item, "name", where),
                role=_req_str(item, "role", where),
                language_input=language_input,
            )
        )
    _require_unique([p.id for p in policies], "policy ids")
    return tuple(policies)


def _require_unique(values: list[str], what: str) -> None:
    if len(set(values)) != len(values):
        raise ConfigError(f"duplicate {what}: {values}")


def load_protocol(config_override: str | Path | None = None) -> ProtocolConfig:
    """Load and cross-check all PGP-0 draft config files."""
    directory = config_dir(config_override)
    raw_protocol = _load_yaml(directory / CONFIG_FILES["protocol"])
    raw_tasks = _load_yaml(directory / CONFIG_FILES["tasks"])
    raw_perturbations = _load_yaml(directory / CONFIG_FILES["perturbations"])
    raw_taxonomy = _load_yaml(directory / CONFIG_FILES["failure_taxonomy"])

    protocol_version = _req_str(raw_protocol, "protocol_version", "protocol.v0.1.yaml")
    for name, raw in (
        ("tasks.v0.1.yaml", raw_tasks),
        ("perturbations.v0.1.yaml", raw_perturbations),
        ("failure-taxonomy.v0.1.yaml", raw_taxonomy),
    ):
        version = _req_str(raw, "protocol_version", name)
        if version != protocol_version:
            raise ConfigError(
                f"{name}: protocol_version {version!r} != protocol {protocol_version!r}"
            )

    tasks = _parse_tasks(raw_tasks)
    perturbations = _parse_perturbations(raw_perturbations)
    failure_labels = _parse_failure_labels(raw_taxonomy)
    policies = _parse_policies(raw_protocol)

    conditions_raw = raw_protocol.get("conditions")
    if not isinstance(conditions_raw, list) or not all(
        isinstance(c, str) for c in conditions_raw
    ):
        raise ConfigError("protocol.v0.1.yaml: 'conditions' must be a list of strings")
    conditions = tuple(conditions_raw)
    expected_conditions = ("nominal",) + tuple(p.id for p in perturbations)
    if conditions != expected_conditions:
        raise ConfigError(
            f"protocol conditions {conditions!r} do not match nominal + perturbations "
            f"{expected_conditions!r}"
        )

    trial_minimums = raw_protocol.get("trial_minimums")
    if not isinstance(trial_minimums, dict):
        raise ConfigError("protocol.v0.1.yaml: 'trial_minimums' must be a mapping")
    hardware_min = trial_minimums.get("hardware")
    sim_min = trial_minimums.get("sim")
    if (
        isinstance(hardware_min, bool)
        or not isinstance(hardware_min, int)
        or hardware_min <= 0
    ):
        raise ConfigError("protocol.v0.1.yaml: trial_minimums.hardware must be a positive integer")
    if isinstance(sim_min, bool) or not isinstance(sim_min, int) or sim_min <= 0:
        raise ConfigError("protocol.v0.1.yaml: trial_minimums.sim must be a positive integer")

    p5_na_raw = raw_perturbations.get("p5_na_for_policies", [])
    if not isinstance(p5_na_raw, list) or not all(isinstance(p, str) for p in p5_na_raw):
        raise ConfigError("perturbations.v0.1.yaml: p5_na_for_policies must be a list of strings")

    return ProtocolConfig(
        protocol_version=protocol_version,
        status=_req_str(raw_protocol, "status", "protocol.v0.1.yaml"),
        freeze_target=_req_str(raw_protocol, "freeze_target", "protocol.v0.1.yaml"),
        tasks=tasks,
        perturbations=perturbations,
        failure_labels=failure_labels,
        policies=policies,
        conditions=conditions,
        hardware_trial_minimum=hardware_min,
        sim_trial_minimum=sim_min,
        time_budget_s=_req_number(raw_protocol, "time_budget_s", "protocol.v0.1.yaml"),
        p5_na_for_policies=tuple(p5_na_raw),
        source_doc=_req_str(raw_protocol, "source_doc", "protocol.v0.1.yaml"),
    )
