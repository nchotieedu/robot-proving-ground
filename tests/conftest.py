from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture(scope="session")
def config():
    from pgp.config import load_protocol

    return load_protocol(REPO_ROOT / "configs" / "pgp-0")


@pytest.fixture
def valid_episode() -> dict:
    from pgp.records import build_episode_record

    return build_episode_record(
        episode_id="ep-001",
        run_id="test-run",
        timestamp_start="2026-12-27T10:00:00.000Z",
        timestamp_end="2026-12-27T10:00:12.500Z",
        arm_id="SO-101",
        policy_id="ACT",
        policy_checkpoint="act-demo-checkpoint",
        task_id="T1",
        condition="nominal",
        perturbation_params_ref="nominal",
        sim_or_hw="sim",
        seed=123456789,
        trial_index=0,
        success=True,
        object_set_id="kit-v0.1",
        layout_id="layout-A",
        camera_setup_id="cam-3",
        operator_id="op-1",
        labeler_id="labeler-1",
        instruction_text="Pick cube → target zone",
        time_budget_s=90,
        time_to_success_s=12.5,
        lighting_lux=420.0,
        video_paths=("video/ep-001.mp4",),
        log_paths=("streams/ep-001.jsonl",),
        notes="test record",
    )


@pytest.fixture
def valid_stream_record() -> dict:
    from pgp.records import build_stream_record

    return build_stream_record(
        t=0,
        frame_refs=("frames/ep-001/0000_front.jpg",),
        joint_state=(0.0, 0.1, -0.2, 0.3, 0.0, 0.5),
        action=(0.01, 0.02, -0.01, 0.0, 0.0, 0.1),
        reward=0.0,
        success=False,
    )
