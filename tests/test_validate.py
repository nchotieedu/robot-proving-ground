from __future__ import annotations

import copy
import json

import pytest

from pgp.cli import main
from pgp.records import EPISODE_FIELDS
from pgp.validate import (
    load_schema,
    validate_episode,
    validate_jsonl,
    validate_record,
    validate_stream_record,
)

LABELS = [
    "NO_GRASP",
    "SLIP_DROP",
    "WRONG_OBJECT",
    "MISPLACE",
    "COLLISION",
    "INCOMPLETE_TIMEOUT",
    "EXTERNAL_INTERRUPT",
    "SYSTEM_FAULT",
]


def _set(key, value):
    def mutate(record):
        record[key] = value

    return mutate


def _delete(key):
    def mutate(record):
        del record[key]

    return mutate


INVALID_EPISODE_CASES = [
    ("missing-condition", _delete("condition"), "'condition' is a required property"),
    ("missing-success", _delete("success"), "'success' is a required property"),
    ("bad-condition", _set("condition", "P9"), "condition"),
    ("bad-sim-or-hw", _set("sim_or_hw", "hardware"), "sim_or_hw"),
    ("bad-task-id", _set("task_id", "T11"), "task_id"),
    ("bad-protocol-version", _set("protocol_version", "pgp-1-v9"), "protocol_version"),
    ("success-with-primary", _set("failure_label_primary", "NO_GRASP"), "failure_label_primary"),
    ("success-with-secondary", _set("failure_label_secondary", "MISPLACE"), "failure_label_secondary"),
    ("failure-without-primary", _set("success", False), "failure_label_primary"),
    ("failure-with-unknown-label", lambda r: r.update(success=False, failure_label_primary="NOT_A_LABEL"), "failure_label_primary"),
    ("failure-with-bad-secondary", lambda r: r.update(success=False, failure_label_primary="NO_GRASP", failure_label_secondary="NOPE"), "failure_label_secondary"),
    ("extra-field", _set("unexpected", 1), "Additional properties"),
    ("negative-seed", _set("seed", -1), "seed"),
    ("string-seed", _set("seed", "123"), "seed"),
    ("bad-timestamp", _set("timestamp_start", "27/12/2026 10:00"), "timestamp_start"),
    ("zero-time-budget", _set("time_budget_s", 0), "time_budget_s"),
    ("negative-instruction-variant", _set("instruction_variant", -1), "instruction_variant"),
    ("bad-instruction-text", _set("instruction_text", 123), "instruction_text"),
    ("negative-lighting", _set("lighting_lux", -5), "lighting_lux"),
    ("bad-video-paths", _set("video_paths", "video/x.mp4"), "video_paths"),
    ("bad-video-path-item", _set("video_paths", [1]), "video_paths"),
    ("bad-log-paths", _set("log_paths", "streams/x.jsonl"), "log_paths"),
    ("bad-notes", _set("notes", 42), "notes"),
    ("bad-success-type", _set("success", "yes"), "success"),
    ("empty-episode-id", _set("episode_id", ""), "episode_id"),
    ("negative-time-to-success", _set("time_to_success_s", -0.1), "time_to_success_s"),
    ("bad-trial-index", _set("trial_index", -1), "trial_index"),
]


@pytest.mark.parametrize(
    "case_id,mutate,expected",
    INVALID_EPISODE_CASES,
    ids=[case[0] for case in INVALID_EPISODE_CASES],
)
def test_invalid_episode_records_are_rejected(valid_episode, case_id, mutate, expected):
    record = copy.deepcopy(valid_episode)
    mutate(record)
    errors = validate_episode(record)
    assert errors, f"{case_id} should have been rejected"
    assert any(expected in error for error in errors), errors


def test_failure_record_with_every_label_is_accepted(valid_episode):
    for label in LABELS:
        record = copy.deepcopy(valid_episode)
        record.update(
            success=False,
            failure_label_primary=label,
            failure_label_secondary=None,
            time_to_success_s=None,
        )
        assert validate_episode(record) == [], label

    record = copy.deepcopy(valid_episode)
    record.update(
        success=False,
        failure_label_primary="COLLISION",
        failure_label_secondary="EXTERNAL_INTERRUPT",
        time_to_success_s=None,
    )
    assert validate_episode(record) == []


def test_all_conditions_and_nullable_fields_are_accepted(valid_episode):
    for condition in ("nominal", "P1", "P2", "P3", "P4", "P5", "P6"):
        record = copy.deepcopy(valid_episode)
        record["condition"] = condition
        record["perturbation_params_ref"] = (
            "nominal" if condition == "nominal" else f"configs/pgp-0/perturbations.v0.1.yaml#{condition}"
        )
        assert validate_episode(record) == [], condition

    record = copy.deepcopy(valid_episode)
    record.update(
        condition="P5",
        instruction_text=None,
        instruction_variant=0,
        success=False,
        failure_label_primary="INCOMPLETE_TIMEOUT",
        failure_label_secondary=None,
        time_to_success_s=None,
        lighting_lux=None,
        video_paths=[],
        log_paths=[],
        notes=None,
    )
    assert validate_episode(record) == []


def test_non_object_records_are_rejected():
    for record in ([], "record", 3, None):
        assert validate_episode(record)


def test_valid_stream_record_passes(valid_stream_record):
    assert validate_stream_record(valid_stream_record) == []


@pytest.mark.parametrize(
    "case_id,mutate,expected",
    [
        ("missing-t", _delete("t"), "'t' is a required property"),
        ("negative-t", _set("t", -1), "t"),
        ("float-t", _set("t", 1.5), "t"),
        ("missing-action", _delete("action"), "'action' is a required property"),
        ("empty-action", _set("action", []), "action"),
        ("bad-action-item", _set("action", ["a"]), "action"),
        ("missing-obs", _delete("obs"), "'obs' is a required property"),
        ("obs-missing-frame-refs", lambda r: r["obs"].pop("frame_refs"), "frame_refs"),
        ("obs-missing-joint-state", lambda r: r["obs"].pop("joint_state"), "joint_state"),
        ("obs-bad-frame-ref", lambda r: r["obs"].update(frame_refs=[1]), "frame_refs"),
        ("obs-bad-joint-state", lambda r: r["obs"].update(joint_state=["x"]), "joint_state"),
        ("obs-extra-key", lambda r: r["obs"].update(extra=1), "Additional properties"),
        ("bad-reward", _set("reward", "high"), "reward"),
        ("bad-success-flag", _set("success", "true"), "success"),
        ("extra-top-level-key", _set("episode_id", "ep-1"), "Additional properties"),
    ],
)
def test_invalid_stream_records_are_rejected(valid_stream_record, case_id, mutate, expected):
    record = copy.deepcopy(valid_stream_record)
    mutate(record)
    errors = validate_stream_record(record)
    assert errors, f"{case_id} should have been rejected"
    assert any(expected in error for error in errors), errors


def test_stream_optional_fields_can_be_omitted(valid_stream_record):
    record = copy.deepcopy(valid_stream_record)
    del record["reward"]
    del record["success"]
    assert validate_stream_record(record) == []
    record["reward"] = None
    record["success"] = None
    assert validate_stream_record(record) == []


def test_validate_jsonl_report_counts(tmp_path, valid_episode):
    path = tmp_path / "mixed.jsonl"
    bad = copy.deepcopy(valid_episode)
    bad["success"] = False
    lines = [
        json.dumps(valid_episode),
        "",
        json.dumps(bad),
        "{not json",
        json.dumps(valid_episode),
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    report = validate_jsonl(path, kind="episode")
    assert report.ok is False
    assert report.records == 4
    assert report.invalid == 2
    assert any("line 3" in error and "failure_label_primary" in error for error in report.errors)
    assert any("line 4" in error and "invalid JSON" in error for error in report.errors)


def test_validate_jsonl_empty_file_is_ok(tmp_path):
    path = tmp_path / "empty.jsonl"
    path.write_text("\n\n", encoding="utf-8")
    report = validate_jsonl(path)
    assert report.ok is True
    assert report.records == 0


def test_validate_jsonl_missing_file(tmp_path):
    report = validate_jsonl(tmp_path / "nope.jsonl")
    assert report.ok is False
    assert report.invalid == 1
    assert "file not found" in report.errors[0]


def test_unknown_kind_raises(valid_episode):
    with pytest.raises(ValueError):
        validate_record(valid_episode, kind="bogus")
    with pytest.raises(ValueError):
        load_schema("bogus")


def test_cli_validate_valid_and_invalid(tmp_path, valid_episode, valid_stream_record, capsys):
    valid_path = tmp_path / "valid.jsonl"
    valid_path.write_text(json.dumps(valid_episode) + "\n", encoding="utf-8")
    assert main(["validate", str(valid_path)]) == 0
    assert "OK: 1 episode record(s) valid" in capsys.readouterr().out

    stream_path = tmp_path / "stream.jsonl"
    stream_path.write_text(json.dumps(valid_stream_record) + "\n", encoding="utf-8")
    assert main(["validate", str(stream_path), "--kind", "stream"]) == 0
    assert "OK: 1 stream record(s) valid" in capsys.readouterr().out
    # Stream records are not episode records: default kind must fail.
    assert main(["validate", str(stream_path)]) == 1
    assert "FAIL: 1 invalid of 1 episode record(s)" in capsys.readouterr().err

    bad_path = tmp_path / "bad.jsonl"
    bad = copy.deepcopy(valid_episode)
    bad["condition"] = "P9"
    bad_path.write_text(json.dumps(bad) + "\n", encoding="utf-8")
    assert main(["validate", str(bad_path)]) == 1
    err = capsys.readouterr().err
    assert "line 1" in err
    assert "condition" in err
    assert "FAIL: 1 invalid of 1 episode record(s)" in err


def test_cli_validate_malformed_and_missing(tmp_path, capsys):
    malformed = tmp_path / "malformed.jsonl"
    malformed.write_text('{"episode_id": "x"\n', encoding="utf-8")
    assert main(["validate", str(malformed)]) == 1
    assert "invalid JSON" in capsys.readouterr().err

    assert main(["validate", str(tmp_path / "missing.jsonl")]) == 1
    assert "file not found" in capsys.readouterr().err


def test_schema_metadata_and_required_fields():
    episode_schema = load_schema("episode")
    stream_schema = load_schema("stream")
    assert episode_schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert stream_schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert tuple(episode_schema["required"]) == EPISODE_FIELDS
    assert episode_schema["properties"]["condition"]["enum"] == [
        "nominal",
        "P1",
        "P2",
        "P3",
        "P4",
        "P5",
        "P6",
    ]
    assert episode_schema["$defs"]["failure_label_id"]["enum"] == LABELS
    assert episode_schema["properties"]["success"]["type"] == "boolean"
    assert stream_schema["required"] == ["t", "obs", "action"]
    assert stream_schema["properties"]["obs"]["required"] == ["frame_refs", "joint_state"]
