"""Sim smoke pipeline: deterministic placeholder rollouts for all 10 tasks × 7 conditions.

THIS IS A PIPELINE SMOKE PLACEHOLDER — NOT MuJoCo physics and NOT benchmark data.
It exercises seeds → conditions → rollouts → labels → JSONL records → schema
validation → summary using the stdlib-only ``PlaceholderBackend``.
"""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .backends.base import RolloutContext
from .backends.placeholder import PlaceholderBackend, PlaceholderPolicy
from .conditions import perturbation_params_ref, reset_descriptor
from .config import load_protocol
from .metrics import retention, wilson_interval
from .paths import repo_root
from .records import build_episode_record, utc_now_iso, write_jsonl
from .seeding import derive_seed
from .validate import validate_episode, validate_stream_record

PLACEHOLDER_NOTICE = (
    "PIPELINE SMOKE PLACEHOLDER — NOT MuJoCo physics and NOT benchmark data."
)
DEFAULT_RUN_ID = "sim-smoke-placeholder-v0.1"
DEFAULT_POLICY_ID = "placeholder-policy"
DEFAULT_POLICY_CHECKPOINT = "none-placeholder-pipeline-smoke"
DEFAULT_ARM_ID = "placeholder-arm"
PLACEHOLDER_NOTES = (
    "PIPELINE SMOKE PLACEHOLDER - synthesized deterministically from the seed; "
    "not MuJoCo physics, not benchmark data."
)
DEFAULT_OUTPUT_DIR = ("runs", "sim-smoke")


@dataclass(frozen=True)
class ConditionSummary:
    condition: str
    trials: int
    successes: int
    rate: float
    wilson_low: float
    wilson_high: float
    retention: float | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "condition": self.condition,
            "trials": self.trials,
            "successes": self.successes,
            "rate": self.rate,
            "wilson_95": [self.wilson_low, self.wilson_high],
            "retention_vs_nominal": self.retention,
        }


@dataclass(frozen=True)
class ValidationSummary:
    episode_records: int
    invalid_episode_records: int
    stream_records: int
    invalid_stream_records: int
    errors: tuple[str, ...]

    @property
    def ok(self) -> bool:
        return self.invalid_episode_records == 0 and self.invalid_stream_records == 0


@dataclass(frozen=True)
class SmokeSummary:
    run_id: str
    protocol_version: str
    protocol_status: str
    output_dir: Path
    episodes_path: Path
    summary_path: Path
    trials_per_cell: int
    task_count: int
    condition_count: int
    conditions: tuple[ConditionSummary, ...]
    overall_successes: int
    overall_trials: int
    failure_label_counts: dict[str, int]
    validation: ValidationSummary


def _placeholder_identifiers(condition: str) -> tuple[str, str, str]:
    object_set_id = (
        "placeholder-object-set-swap" if condition == "P4" else "placeholder-object-set"
    )
    layout_id = (
        "placeholder-layout-clutter" if condition == "P3" else "placeholder-layout"
    )
    camera_setup_id = (
        "placeholder-camera-shifted" if condition == "P1" else "placeholder-camera"
    )
    return object_set_id, layout_id, camera_setup_id


def _build_condition_summaries(
    records: list[dict[str, Any]],
    conditions: tuple[str, ...],
) -> tuple[tuple[ConditionSummary, ...], int, int]:
    counts: dict[str, list[int]] = {condition: [0, 0] for condition in conditions}
    for record in records:
        bucket = counts[record["condition"]]
        bucket[0] += 1
        if record["success"]:
            bucket[1] += 1

    nominal_trials, nominal_successes = counts["nominal"]
    nominal_rate = nominal_successes / nominal_trials if nominal_trials else 0.0

    summaries: list[ConditionSummary] = []
    overall_successes = 0
    overall_trials = 0
    for condition in conditions:
        trials, successes = counts[condition]
        rate = successes / trials if trials else 0.0
        low, high = wilson_interval(successes, trials) if trials else (0.0, 0.0)
        summaries.append(
            ConditionSummary(
                condition=condition,
                trials=trials,
                successes=successes,
                rate=rate,
                wilson_low=low,
                wilson_high=high,
                retention=retention(nominal_rate, rate) if trials else None,
            )
        )
        overall_successes += successes
        overall_trials += trials
    return tuple(summaries), overall_successes, overall_trials


def run_sim_smoke(
    *,
    output_dir: str | Path | None = None,
    run_id: str = DEFAULT_RUN_ID,
    trials_per_cell: int = 1,
    config_override: str | Path | None = None,
    schema_override: str | Path | None = None,
) -> SmokeSummary:
    """Run the placeholder pipeline for every task × condition and validate the output.

    Writes ``episodes.jsonl``, ``streams/<episode_id>.jsonl`` and ``summary.json``
    under ``output_dir`` (default: ``runs/sim-smoke``, which is gitignored).
    """
    if isinstance(trials_per_cell, bool) or not isinstance(trials_per_cell, int) or trials_per_cell < 1:
        raise ValueError("trials_per_cell must be a positive integer")
    if not isinstance(run_id, str) or not run_id.strip():
        raise ValueError("run_id must be a non-empty string")

    config = load_protocol(config_override)
    if output_dir is None:
        out_dir = repo_root() / DEFAULT_OUTPUT_DIR[0] / DEFAULT_OUTPUT_DIR[1]
    else:
        out_dir = Path(output_dir).expanduser()
    out_dir = out_dir.resolve()
    streams_dir = out_dir / "streams"
    if streams_dir.exists():
        shutil.rmtree(streams_dir)
    streams_dir.mkdir(parents=True, exist_ok=True)

    backend = PlaceholderBackend()
    episodes: list[dict[str, Any]] = []
    stream_files: dict[str, list[dict[str, Any]]] = {}
    episode_errors: list[str] = []
    stream_errors: list[str] = []
    invalid_episode_records = 0
    invalid_stream_records = 0
    stream_record_count = 0

    for condition in config.conditions:
        object_set_id, layout_id, camera_setup_id = _placeholder_identifiers(condition)
        for task in config.tasks:
            for trial_index in range(trials_per_cell):
                seed = derive_seed(
                    run_id,
                    DEFAULT_ARM_ID,
                    DEFAULT_POLICY_ID,
                    task.id,
                    condition,
                    trial_index,
                )
                instruction_variant: int | None = None
                if condition == "P5":
                    instruction_variant = seed % 3
                    instruction_text = (
                        f"[placeholder paraphrase {instruction_variant}] {task.name}"
                    )
                else:
                    instruction_text = f"[placeholder] {task.name}"
                descriptor = reset_descriptor(condition, config)
                episode_id = f"{run_id}-{task.id}-{condition}-t{trial_index:02d}"
                rollout_context = RolloutContext(
                    episode_id=episode_id,
                    run_id=run_id,
                    arm_id=DEFAULT_ARM_ID,
                    policy_id=DEFAULT_POLICY_ID,
                    policy_checkpoint=DEFAULT_POLICY_CHECKPOINT,
                    task_id=task.id,
                    task_name=task.name,
                    condition=condition,
                    seed=seed,
                    trial_index=trial_index,
                    time_budget_s=task.time_budget_s,
                    instruction_text=instruction_text,
                    instruction_variant=instruction_variant,
                    reset=descriptor,
                    perturbation=descriptor.perturbation,
                )
                policy = PlaceholderPolicy()
                timestamp_start = utc_now_iso()
                result = backend.rollout(policy=policy, context=rollout_context)
                timestamp_end = utc_now_iso()

                stream_rel_path = f"streams/{episode_id}.jsonl"
                record = build_episode_record(
                    episode_id=episode_id,
                    run_id=run_id,
                    timestamp_start=timestamp_start,
                    timestamp_end=timestamp_end,
                    protocol_version=config.protocol_version,
                    arm_id=DEFAULT_ARM_ID,
                    policy_id=DEFAULT_POLICY_ID,
                    policy_checkpoint=DEFAULT_POLICY_CHECKPOINT,
                    task_id=task.id,
                    condition=condition,
                    perturbation_params_ref=perturbation_params_ref(condition),
                    sim_or_hw="sim",
                    seed=seed,
                    trial_index=trial_index,
                    instruction_text=instruction_text,
                    instruction_variant=instruction_variant,
                    time_budget_s=task.time_budget_s,
                    time_to_success_s=result.time_to_success_s,
                    success=result.success,
                    failure_label_primary=result.failure_label_primary,
                    failure_label_secondary=result.failure_label_secondary,
                    object_set_id=object_set_id,
                    layout_id=layout_id,
                    camera_setup_id=camera_setup_id,
                    lighting_lux=None,
                    video_paths=(),
                    log_paths=(stream_rel_path,),
                    operator_id="sim-smoke-operator",
                    labeler_id="placeholder-auto-labeler",
                    notes=PLACEHOLDER_NOTES,
                )

                problems = validate_episode(record, schema_override)
                if problems:
                    invalid_episode_records += 1
                    episode_errors.extend(
                        f"episode {episode_id}: {problem}" for problem in problems
                    )
                episodes.append(record)

                stream_records = list(result.stream_records)
                stream_record_count += len(stream_records)
                for index, stream_record in enumerate(stream_records):
                    stream_problems = validate_stream_record(stream_record, schema_override)
                    if stream_problems:
                        invalid_stream_records += 1
                        stream_errors.extend(
                            f"stream {stream_rel_path}[{index}]: {problem}"
                            for problem in stream_problems
                        )
                stream_files[stream_rel_path] = stream_records

    episodes_path = out_dir / "episodes.jsonl"
    write_jsonl(episodes_path, episodes)
    for rel_path, stream_records in stream_files.items():
        write_jsonl(out_dir / rel_path, stream_records)

    condition_summaries, overall_successes, overall_trials = _build_condition_summaries(
        episodes, config.conditions
    )
    failure_label_counts = {label_id: 0 for label_id in config.failure_label_ids()}
    for record in episodes:
        if not record["success"]:
            label = record["failure_label_primary"]
            if label is not None:
                failure_label_counts[label] = failure_label_counts.get(label, 0) + 1

    validation = ValidationSummary(
        episode_records=len(episodes),
        invalid_episode_records=invalid_episode_records,
        stream_records=stream_record_count,
        invalid_stream_records=invalid_stream_records,
        errors=tuple(episode_errors + stream_errors),
    )
    overall_low, overall_high = (
        wilson_interval(overall_successes, overall_trials)
        if overall_trials
        else (0.0, 0.0)
    )
    summary_path = out_dir / "summary.json"
    summary_document: dict[str, Any] = {
        "status": "draft",
        "placeholder": True,
        "notice": PLACEHOLDER_NOTICE,
        "protocol_version": config.protocol_version,
        "run_id": run_id,
        "sim_or_hw": "sim",
        "task_count": len(config.tasks),
        "condition_count": len(config.conditions),
        "trials_per_cell": trials_per_cell,
        "episode_records": len(episodes),
        "stream_records": stream_record_count,
        "overall": {
            "trials": overall_trials,
            "successes": overall_successes,
            "rate": (overall_successes / overall_trials) if overall_trials else 0.0,
            "wilson_95": [overall_low, overall_high],
        },
        "by_condition": [item.to_dict() for item in condition_summaries],
        "failure_label_counts": failure_label_counts,
        "validation": {
            "ok": validation.ok,
            "episode_records": validation.episode_records,
            "invalid_episode_records": validation.invalid_episode_records,
            "stream_records": validation.stream_records,
            "invalid_stream_records": validation.invalid_stream_records,
            "errors": list(validation.errors),
        },
        "note": (
            "Placeholder outcomes are synthesized from seeds for pipeline testing only; "
            "they are not benchmark results. Tasks and parameters are draft until the "
            "day-14 freeze."
        ),
    }
    summary_path.write_text(
        json.dumps(summary_document, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    return SmokeSummary(
        run_id=run_id,
        protocol_version=config.protocol_version,
        protocol_status=config.status,
        output_dir=out_dir,
        episodes_path=episodes_path,
        summary_path=summary_path,
        trials_per_cell=trials_per_cell,
        task_count=len(config.tasks),
        condition_count=len(config.conditions),
        conditions=condition_summaries,
        overall_successes=overall_successes,
        overall_trials=overall_trials,
        failure_label_counts=failure_label_counts,
        validation=validation,
    )


def format_smoke_summary(summary: SmokeSummary) -> str:
    """Render the short human-readable smoke summary printed by the CLI."""
    lines = [
        PLACEHOLDER_NOTICE,
        f"protocol_version: {summary.protocol_version} (status: {summary.protocol_status}; provisional until day-14 freeze)",
        f"run_id: {summary.run_id}",
        (
            f"matrix: {summary.task_count} tasks x {summary.condition_count} conditions "
            f"x {summary.trials_per_cell} trial(s)/cell = {summary.overall_trials} episodes "
            f"(placeholder policy, sim)"
        ),
        f"episodes: {summary.episodes_path}",
        f"summary: {summary.summary_path}",
    ]
    validation = summary.validation
    if validation.ok:
        lines.append(
            f"validation: OK — {validation.episode_records}/{validation.episode_records} "
            f"episode records, {validation.stream_records}/{validation.stream_records} "
            f"stream records valid"
        )
    else:
        lines.append(
            "validation: FAILED — "
            f"{validation.invalid_episode_records} invalid of {validation.episode_records} "
            f"episode records, {validation.invalid_stream_records} invalid of "
            f"{validation.stream_records} stream records"
        )
    header = f"{'condition':<10} {'n':>4} {'ok':>4} {'rate':>6} {'wilson95':<16} {'retention':>9}"
    lines.append(header)
    for item in summary.conditions:
        interval = f"[{item.wilson_low:.3f}, {item.wilson_high:.3f}]"
        retention_text = "undefined" if item.retention is None else f"{item.retention:.2f}"
        lines.append(
            f"{item.condition:<10} {item.trials:>4} {item.successes:>4} "
            f"{item.rate:>6.2f} {interval:<16} {retention_text:>9}"
        )
    overall_rate = (
        summary.overall_successes / summary.overall_trials
        if summary.overall_trials
        else 0.0
    )
    overall_low, overall_high = (
        wilson_interval(summary.overall_successes, summary.overall_trials)
        if summary.overall_trials
        else (0.0, 0.0)
    )
    lines.append(
        f"overall: {summary.overall_successes}/{summary.overall_trials} = {overall_rate:.2f} "
        f"(wilson95 [{overall_low:.3f}, {overall_high:.3f}])"
    )
    label_text = ", ".join(
        f"{label}={count}" for label, count in summary.failure_label_counts.items()
    )
    lines.append(f"failure labels (primary): {label_text}")
    lines.append("note: placeholder outcomes are synthesized from seeds; not benchmark data.")
    return "\n".join(lines)
