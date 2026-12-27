from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone

import pytest

from pgp.records import (
    EPISODE_FIELDS,
    build_episode_record,
    build_stream_record,
    format_utc,
    utc_now_iso,
    write_jsonl,
)
from pgp.validate import validate_episode, validate_stream_record

ISO_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})$"
)


def test_build_episode_record_has_exact_protocol_fields_in_order(valid_episode):
    assert tuple(valid_episode) == EPISODE_FIELDS
    assert len(EPISODE_FIELDS) == 30
    assert validate_episode(valid_episode) == []


def test_builder_enforces_success_and_label_rules():
    common = dict(
        episode_id="ep-1",
        run_id="run-1",
        timestamp_start="2026-12-27T10:00:00Z",
        timestamp_end="2026-12-27T10:00:01Z",
        arm_id="SO-101",
        policy_id="ACT",
        policy_checkpoint="ckpt",
        task_id="T1",
        condition="nominal",
        perturbation_params_ref="nominal",
        sim_or_hw="hw",
        seed=1,
        trial_index=0,
        object_set_id="kit",
        layout_id="layout",
        camera_setup_id="cam",
        operator_id="op",
        labeler_id="lab",
    )
    with pytest.raises(ValueError, match="must not carry failure labels"):
        build_episode_record(**common, success=True, failure_label_primary="NO_GRASP")
    with pytest.raises(ValueError, match="must not carry failure labels"):
        build_episode_record(**common, success=True, failure_label_secondary="MISPLACE")
    with pytest.raises(ValueError, match="must carry a failure_label_primary"):
        build_episode_record(**common, success=False)

    failed = build_episode_record(
        **common, success=False, failure_label_primary="SLIP_DROP"
    )
    assert failed["failure_label_primary"] == "SLIP_DROP"
    assert validate_episode(failed) == []


def test_write_jsonl_round_trip_and_unicode(tmp_path, valid_episode):
    target = tmp_path / "nested" / "episodes.jsonl"
    count = write_jsonl(target, [valid_episode, valid_episode])
    assert count == 2
    raw = target.read_bytes()
    assert b"\r\n" not in raw
    assert raw.endswith(b"\n")
    lines = target.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert json.loads(lines[0]) == valid_episode
    assert "→" in lines[0]
    assert "\\u2192" not in lines[0]


def test_build_stream_record(valid_stream_record):
    assert set(valid_stream_record) == {"t", "obs", "action", "reward", "success"}
    assert set(valid_stream_record["obs"]) == {"frame_refs", "joint_state"}
    assert validate_stream_record(valid_stream_record) == []


def test_utc_helpers():
    now = utc_now_iso()
    assert ISO_RE.match(now)
    aware = datetime(2026, 12, 27, 12, 0, 0, 123000, tzinfo=timezone(timedelta(hours=2)))
    assert format_utc(aware) == "2026-12-27T10:00:00.123Z"
    with pytest.raises(ValueError):
        format_utc(datetime(2026, 12, 27, 12, 0, 0))
