from __future__ import annotations

import os
import subprocess
import sys

import pytest

from pgp.adapters.lerobot_adapter import LeRobotAdapter, require_lerobot
from pgp.backends.base import RolloutContext
from pgp.backends.placeholder import (
    PLACEHOLDER_SUCCESS_RATES,
    PlaceholderBackend,
    PlaceholderPolicy,
)
from pgp.conditions import (
    perturbation_descriptors,
    perturbation_params_ref,
    reset_descriptor,
)
from pgp.policy import Observation, Policy, ResetContext
from pgp.records import build_episode_record
from pgp.seeding import derive_seed
from pgp.validate import validate_episode, validate_stream_record

LABELS = {
    "NO_GRASP",
    "SLIP_DROP",
    "WRONG_OBJECT",
    "MISPLACE",
    "COLLISION",
    "INCOMPLETE_TIMEOUT",
    "EXTERNAL_INTERRUPT",
    "SYSTEM_FAULT",
}


class RecordingPolicy(Policy):
    policy_id = "recording-test-policy"

    def __init__(self) -> None:
        self.reset_contexts: list[ResetContext] = []
        self.observations: list[Observation] = []

    def reset(self, context: ResetContext) -> None:
        self.reset_contexts.append(context)

    def act(self, observation: Observation) -> list[float]:
        self.observations.append(observation)
        return [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]


def test_policy_interface_is_abstract():
    with pytest.raises(TypeError):
        Policy()  # type: ignore[abstract]


def test_policy_context_helpers():
    context = ResetContext(
        task_id="T1",
        condition="P5",
        seed=42,
        trial_index=1,
        arm_id="SO-101",
        policy_id="SmolVLA",
        instruction_text="paraphrase",
        instruction_variant=2,
    )
    payload = context.to_dict()
    assert payload["task_id"] == "T1"
    assert payload["condition"] == "P5"
    assert payload["instruction_variant"] == 2
    assert payload["perturbation"] is None

    observation = Observation(
        t_ms=250, joint_state=(0.0, 0.5), frame_refs=("frame-0.jpg",)
    )
    assert observation.to_dict() == {
        "t": 250,
        "obs": {"frame_refs": ["frame-0.jpg"], "joint_state": [0.0, 0.5]},
    }


def test_nominal_reset_descriptor(config):
    descriptor = reset_descriptor("nominal", config)
    assert descriptor.condition == "nominal"
    assert descriptor.perturbation is None
    assert descriptor.objects_back_to_start is True
    assert descriptor.distractors_unchanged is True
    assert descriptor.camera_and_lighting_reverified is True
    assert descriptor.arm_home_pose == "home"
    checklist = " ".join(descriptor.checklist).lower()
    for token in ("objects", "distractors", "camera", "lighting", "home"):
        assert token in checklist


def test_perturbation_descriptors_match_config(config):
    descriptors = perturbation_descriptors(config)
    assert list(descriptors) == ["P1", "P2", "P3", "P4", "P5", "P6"]
    for perturbation in config.perturbations:
        descriptor = descriptors[perturbation.id]
        assert descriptor.code == perturbation.id
        assert descriptor.name == perturbation.name
        assert descriptor.sim_instruction == perturbation.sim
        assert descriptor.hardware_instruction == perturbation.hardware
        assert descriptor.params_ref == f"configs/pgp-0/perturbations.v0.1.yaml#{perturbation.id}"
        reset = reset_descriptor(perturbation.id, config)
        assert reset.condition == perturbation.id
        assert reset.perturbation == descriptor
        assert reset.objects_back_to_start is True

    assert descriptors["P5"].is_na_for("ACT") is True
    assert descriptors["P5"].is_na_for("SmolVLA") is False
    for code in ("P1", "P2", "P3", "P4", "P6"):
        assert descriptors[code].na_for_policies == ()


def test_perturbation_params_ref_and_unknown_condition(config):
    assert perturbation_params_ref("nominal") == "nominal"
    assert perturbation_params_ref("P1") == "configs/pgp-0/perturbations.v0.1.yaml#P1"
    with pytest.raises(ValueError):
        reset_descriptor("P9", config)


def test_placeholder_backend_runs_policy_reset_and_act():
    config_conditions = set(PLACEHOLDER_SUCCESS_RATES)
    assert config_conditions == {"nominal", "P1", "P2", "P3", "P4", "P5", "P6"}

    policy = RecordingPolicy()
    context = RolloutContext(
        episode_id="ep-test",
        run_id="run-test",
        arm_id="placeholder-arm",
        policy_id=policy.policy_id,
        policy_checkpoint="none",
        task_id="T1",
        task_name="Pick cube → target zone",
        condition="nominal",
        seed=7,
        trial_index=0,
        time_budget_s=90,
    )
    backend = PlaceholderBackend()
    result = backend.rollout(policy=policy, context=context)
    assert backend.is_placeholder is True
    assert "placeholder" in backend.name
    assert len(policy.reset_contexts) == 1
    assert policy.reset_contexts[0].task_id == "T1"
    assert policy.reset_contexts[0].seed == 7
    assert policy.reset_contexts[0].condition == "nominal"
    assert len(policy.observations) == len(result.stream_records) >= 4
    assert all(obs.frame_refs and len(obs.joint_state) == 6 for obs in policy.observations)
    assert [record["t"] for record in result.stream_records] == [
        index * 250 for index in range(len(result.stream_records))
    ]
    for record in result.stream_records:
        assert validate_stream_record(record) == []


def test_placeholder_policy_requires_reset_and_is_deterministic():
    policy = PlaceholderPolicy()
    observation = Observation(t_ms=0, joint_state=(0.1, 0.2))
    with pytest.raises(RuntimeError):
        policy.act(observation)

    context = ResetContext(task_id="T1", condition="nominal", seed=1234, trial_index=0)
    first = PlaceholderPolicy()
    first.reset(context)
    actions_a = [first.act(observation) for _ in range(3)]
    second = PlaceholderPolicy()
    second.reset(context)
    actions_b = [second.act(observation) for _ in range(3)]
    assert actions_a == actions_b
    assert len(actions_a[0]) == 2


def test_placeholder_backend_is_deterministic_and_honest():
    context = RolloutContext(
        episode_id="ep-det",
        run_id="run-det",
        arm_id="placeholder-arm",
        policy_id="placeholder-policy",
        policy_checkpoint="none",
        task_id="T4",
        task_name="Push object to target",
        condition="P2",
        seed=999,
        trial_index=0,
        time_budget_s=90,
    )
    first = PlaceholderBackend().rollout(policy=PlaceholderPolicy(), context=context)
    second = PlaceholderBackend().rollout(policy=PlaceholderPolicy(), context=context)
    assert first == second
    assert first.success is True or first.failure_label_primary in LABELS


def test_placeholder_backend_exercises_success_failure_and_all_labels():
    backend = PlaceholderBackend()
    labels_seen: set[str] = set()
    successes = 0
    failures = 0
    for condition in PLACEHOLDER_SUCCESS_RATES:
        for seed in range(300):
            context = RolloutContext(
                episode_id=f"ep-{condition}-{seed}",
                run_id="run-probe",
                arm_id="placeholder-arm",
                policy_id="placeholder-policy",
                policy_checkpoint="none",
                task_id="T1",
                task_name="Pick cube → target zone",
                condition=condition,
                seed=seed,
                trial_index=0,
                time_budget_s=90,
            )
            result = backend.rollout(policy=PlaceholderPolicy(), context=context)
            if result.success:
                successes += 1
                assert result.failure_label_primary is None
                assert result.failure_label_secondary is None
                assert result.time_to_success_s is not None
                assert 0 < result.time_to_success_s <= 90
                final = [r for r in result.stream_records if r["success"] is True]
                assert len(final) == 1 and final[0]["reward"] == 1.0
            else:
                failures += 1
                assert result.failure_label_primary in LABELS
                assert result.time_to_success_s is None
                labels_seen.add(result.failure_label_primary)
                if result.failure_label_secondary is not None:
                    assert result.failure_label_secondary in LABELS
                    assert result.failure_label_secondary != result.failure_label_primary
                assert all(r["success"] is False for r in result.stream_records)
                assert all(r["reward"] == 0.0 for r in result.stream_records)
    assert successes > 0 and failures > 0
    assert labels_seen == LABELS


def test_placeholder_output_validates_as_episode_record():
    seed = derive_seed("run-1", "placeholder-arm", "placeholder-policy", "T1", "P1", 0)
    record = build_episode_record(
        episode_id="ep-1",
        run_id="run-1",
        timestamp_start="2026-12-27T10:00:00.000Z",
        timestamp_end="2026-12-27T10:00:01.000Z",
        arm_id="placeholder-arm",
        policy_id="placeholder-policy",
        policy_checkpoint="none-placeholder-pipeline-smoke",
        task_id="T1",
        condition="P1",
        perturbation_params_ref="configs/pgp-0/perturbations.v0.1.yaml#P1",
        sim_or_hw="sim",
        seed=seed,
        trial_index=0,
        success=False,
        failure_label_primary="NO_GRASP",
        object_set_id="placeholder-object-set",
        layout_id="placeholder-layout",
        camera_setup_id="placeholder-camera-shifted",
        operator_id="sim-smoke-operator",
        labeler_id="placeholder-auto-labeler",
        notes="PIPELINE SMOKE PLACEHOLDER",
    )
    assert validate_episode(record) == []


def test_lerobot_adapter_is_a_documented_seam():
    adapter = LeRobotAdapter(policy_id="ACT", checkpoint="ckpt-path")
    assert adapter.policy_id == "ACT"
    assert adapter.checkpoint == "ckpt-path"
    with pytest.raises(NotImplementedError, match="seam"):
        adapter.reset(ResetContext(task_id="T1", condition="nominal", seed=1, trial_index=0))
    with pytest.raises(NotImplementedError, match="seam"):
        adapter.act(Observation(t_ms=0, joint_state=(0.0,)))
    with pytest.raises(ValueError):
        LeRobotAdapter(policy_id="", checkpoint="ckpt-path")


def test_lerobot_adapter_import_does_not_import_lerobot(repo_root):
    env = dict(os.environ)
    env["PYTHONPATH"] = str(repo_root / "src") + os.pathsep + env.get("PYTHONPATH", "")
    script = (
        "import sys; import pgp.adapters.lerobot_adapter as m; "
        "assert 'lerobot' not in sys.modules; print('ok')"
    )
    completed = subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        text=True,
        env=env,
        cwd=repo_root,
    )
    assert completed.returncode == 0, completed.stderr
    assert completed.stdout.strip() == "ok"


def test_require_lerobot_explains_optional_extra_or_stub():
    try:
        require_lerobot()
    except ImportError as exc:
        assert "optional extra" in str(exc)
    except NotImplementedError as exc:  # if lerobot is installed locally
        assert "seam" in str(exc)
    else:  # pragma: no cover
        pytest.fail("require_lerobot() must not silently succeed")
