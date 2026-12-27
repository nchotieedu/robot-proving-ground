"""Flight-recorder record builder and JSONL helpers."""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import PROTOCOL_VERSION

# Protocol draft v0.1, section 7 (field names, in protocol order).
EPISODE_FIELDS: tuple[str, ...] = (
    "episode_id",
    "run_id",
    "timestamp_start",
    "timestamp_end",
    "protocol_version",
    "arm_id",
    "policy_id",
    "policy_checkpoint",
    "task_id",
    "condition",
    "perturbation_params_ref",
    "sim_or_hw",
    "seed",
    "trial_index",
    "instruction_text",
    "instruction_variant",
    "time_budget_s",
    "time_to_success_s",
    "success",
    "failure_label_primary",
    "failure_label_secondary",
    "object_set_id",
    "layout_id",
    "camera_setup_id",
    "lighting_lux",
    "video_paths",
    "log_paths",
    "operator_id",
    "labeler_id",
    "notes",
)


def format_utc(moment: datetime) -> str:
    """Format a datetime as RFC 3339 UTC with millisecond precision."""
    if moment.tzinfo is None:
        raise ValueError("datetime must be timezone-aware")
    utc = moment.astimezone(timezone.utc)
    return utc.strftime("%Y-%m-%dT%H:%M:%S.") + f"{utc.microsecond // 1000:03d}Z"


def utc_now_iso() -> str:
    """Current UTC time as an RFC 3339 string (millisecond precision)."""
    return format_utc(datetime.now(timezone.utc))


def build_episode_record(
    *,
    episode_id: str,
    run_id: str,
    timestamp_start: str,
    timestamp_end: str,
    arm_id: str,
    policy_id: str,
    policy_checkpoint: str,
    task_id: str,
    condition: str,
    perturbation_params_ref: str,
    sim_or_hw: str,
    seed: int,
    trial_index: int,
    success: bool,
    object_set_id: str,
    layout_id: str,
    camera_setup_id: str,
    operator_id: str,
    labeler_id: str,
    protocol_version: str = PROTOCOL_VERSION,
    instruction_text: str | None = None,
    instruction_variant: int | None = None,
    time_budget_s: float = 90,
    time_to_success_s: float | None = None,
    failure_label_primary: str | None = None,
    failure_label_secondary: str | None = None,
    lighting_lux: float | None = None,
    video_paths: Iterable[str] = (),
    log_paths: Iterable[str] = (),
    notes: str | None = None,
) -> dict[str, Any]:
    """Build an episode record with all 30 protocol §7 fields.

    Raises ``ValueError`` when the success flag and failure labels contradict
    the protocol rules (success -> no labels; failure -> a primary label).
    """
    if success and (failure_label_primary is not None or failure_label_secondary is not None):
        raise ValueError("a successful episode must not carry failure labels")
    if not success and failure_label_primary is None:
        raise ValueError("a failed episode must carry a failure_label_primary")
    record: dict[str, Any] = {
        "episode_id": episode_id,
        "run_id": run_id,
        "timestamp_start": timestamp_start,
        "timestamp_end": timestamp_end,
        "protocol_version": protocol_version,
        "arm_id": arm_id,
        "policy_id": policy_id,
        "policy_checkpoint": policy_checkpoint,
        "task_id": task_id,
        "condition": condition,
        "perturbation_params_ref": perturbation_params_ref,
        "sim_or_hw": sim_or_hw,
        "seed": seed,
        "trial_index": trial_index,
        "instruction_text": instruction_text,
        "instruction_variant": instruction_variant,
        "time_budget_s": time_budget_s,
        "time_to_success_s": time_to_success_s,
        "success": success,
        "failure_label_primary": failure_label_primary,
        "failure_label_secondary": failure_label_secondary,
        "object_set_id": object_set_id,
        "layout_id": layout_id,
        "camera_setup_id": camera_setup_id,
        "lighting_lux": lighting_lux,
        "video_paths": list(video_paths),
        "log_paths": list(log_paths),
        "operator_id": operator_id,
        "labeler_id": labeler_id,
        "notes": notes,
    }
    assert tuple(record) == EPISODE_FIELDS
    return record


def build_stream_record(
    *,
    t: int,
    frame_refs: Iterable[str],
    joint_state: Iterable[float],
    action: Iterable[float],
    reward: float | None = None,
    success: bool | None = None,
) -> dict[str, Any]:
    """Build one per-timestep stream record (draft stream schema)."""
    return {
        "t": t,
        "obs": {
            "frame_refs": list(frame_refs),
            "joint_state": [float(v) for v in joint_state],
        },
        "action": [float(v) for v in action],
        "reward": None if reward is None else float(reward),
        "success": success,
    }


def write_jsonl(path: str | Path, records: Iterable[Mapping[str, Any]]) -> int:
    """Write records as UTF-8 JSONL with LF newlines; returns the record count."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with target.open("w", encoding="utf-8", newline="\n") as handle:
        for record in records:
            handle.write(
                json.dumps(record, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
            )
            handle.write("\n")
            count += 1
    return count
