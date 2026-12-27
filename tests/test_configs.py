from __future__ import annotations

from pathlib import Path

import pytest
import yaml

EXPECTED_TASKS = {
    "T1": (
        "Pick cube → target zone",
        "Cube ends inside 10 cm target ring, no contact with gripper at 2 s",
    ),
    "T2": (
        "Stack block A on block B",
        "Block A rests on B for 2 s, within 2 cm of B's centre",
    ),
    "T3": ("Drop ball into cup", "Ball is inside cup at end of 2 s settle"),
    "T4": (
        "Push object to target",
        "Object's centre inside target zone after push, no lift required",
    ),
    "T5": ("Pick from tray → bin", "Object is in bin, not resting on tray or table"),
    "T6": ("Place ring on peg", "Ring hangs on peg without support for 2 s"),
    "T7": (
        "Open-lid container → place object",
        "Lid rotated open ≥ 60° and object inside, lid may be resting open",
    ),
    "T8": ("Sort two objects by colour", "Both objects in correct colour bin"),
    "T9": (
        "Hand object to marked hand position",
        "Object released within 8 cm of marked zone, stationary",
    ),
    "T10": (
        "Press button / toggle switch",
        "Button pressed (indicator changes state) or switch toggled, held 1 s",
    ),
}

EXPECTED_PERTURBATIONS = {
    "P1": (
        "Camera viewpoint",
        "Move/add camera pose by 20 cm lateral and 15° yaw; no new static features",
        "Re-aim one camera 20 cm lateral / 15°; wrist camera unchanged",
    ),
    "P2": (
        "Lighting",
        "Directional light intensity reduced 60%, shifted 30° elevation, cooler colour",
        "Dim panel to 60% and angle from side; add small glare source; record lux at workspace",
    ),
    "P3": (
        "Clutter / background",
        "Add 4 distractor objects (fixed set) around workspace; randomise their yaw",
        "Same 4 distractors in fixed start positions (3 layouts)",
    ),
    "P4": (
        "Object swap",
        "Replace target object with fixed same-affordance alternative (different colour, ±20% size, ±30% weight)",
        "Same physical swap kit",
    ),
    "P5": (
        "Instruction paraphrase",
        'Three fixed rewrites of the task instruction fed at trial start (e.g., "put the cube in the ring" / "move the block to the green target" / "place it in the circle"); list locked',
        "Same; for policies using language, list locked; for ACT, noted as N/A (report separately)",
    ),
    "P6": (
        "Occlusion / human motion",
        "Scripted occluder enters view for 1.5 s at a fixed cue (e.g., 30% of nominal task time), then leaves; no contact",
        "Scripted human hand/forearm enters workspace zone for ~1.5 s at cue, withdraws; no object contact",
    ),
}

EXPECTED_LABELS = {
    "NO_GRASP": (
        "Gripper closes without securing the target object",
        "misaligned approach, wrong height",
    ),
    "SLIP_DROP": (
        "Object secured then lost during transport/lift",
        "low friction, poor grip force, fast motion",
    ),
    "WRONG_OBJECT": (
        "Wrong/extra/absent object selected",
        "clutter, object swap, perception error",
    ),
    "MISPLACE": (
        "Object released at wrong target, wrong orientation or unstable pose",
        "target error, imprecise placement",
    ),
    "COLLISION": (
        "Unintended contact with bench, prop, camera rig, arm or human zone; or object toppled",
        "path planning, occlusion",
    ),
    "INCOMPLETE_TIMEOUT": (
        "Task not completed within the time budget, without a more specific failure",
        "slow motion, retries, stall",
    ),
    "EXTERNAL_INTERRUPT": (
        "Episode aborted or made unrecoverable by the scripted human/occluder entering the workspace",
        "P6, safety stop",
    ),
    "SYSTEM_FAULT": (
        "Calibration, servo, comms, power or software fault independent of policy behaviour",
        "hardware fault, clock/log failure",
    ),
}


def _protocol_text(repo_root: Path) -> str:
    return (repo_root / "docs" / "pgp-0" / "protocol-draft-v0.1.md").read_text(
        encoding="utf-8"
    )


def _raw_config(repo_root: Path, name: str) -> dict:
    return yaml.safe_load(
        (repo_root / "configs" / "pgp-0" / name).read_text(encoding="utf-8")
    )


def test_ten_tasks_with_exact_ids(config):
    assert config.task_ids() == tuple(f"T{index}" for index in range(1, 11))
    assert len(config.tasks) == 10


def test_task_names_criteria_and_budget_match_protocol(config, repo_root):
    protocol = _protocol_text(repo_root)
    for task in config.tasks:
        expected_name, expected_criterion = EXPECTED_TASKS[task.id]
        assert task.name == expected_name
        assert task.success_criterion == expected_criterion
        assert task.time_budget_s == 90
        assert task.status == "draft"
        assert task.name in protocol
        assert task.success_criterion in protocol


def test_six_perturbations_with_exact_ids_and_values(config, repo_root):
    protocol = _protocol_text(repo_root)
    assert config.perturbation_ids() == ("P1", "P2", "P3", "P4", "P5", "P6")
    assert len(config.perturbations) == 6
    for perturbation in config.perturbations:
        expected_name, expected_sim, expected_hardware = EXPECTED_PERTURBATIONS[
            perturbation.id
        ]
        assert perturbation.name == expected_name
        assert perturbation.sim == expected_sim
        assert perturbation.hardware == expected_hardware
        assert perturbation.name in protocol
        assert perturbation.sim in protocol
        assert perturbation.hardware in protocol
    assert config.p5_na_for_policies == ("ACT",)


def test_eight_failure_labels_with_exact_ids_and_definitions(config, repo_root):
    protocol = _protocol_text(repo_root)
    expected_ids = (
        "NO_GRASP",
        "SLIP_DROP",
        "WRONG_OBJECT",
        "MISPLACE",
        "COLLISION",
        "INCOMPLETE_TIMEOUT",
        "EXTERNAL_INTERRUPT",
        "SYSTEM_FAULT",
    )
    assert config.failure_label_ids() == expected_ids
    assert len(config.failure_labels) == 8
    for label in config.failure_labels:
        expected_definition, expected_trigger = EXPECTED_LABELS[label.id]
        assert label.definition == expected_definition
        assert label.typical_trigger == expected_trigger
        assert label.definition in protocol
        assert label.typical_trigger in protocol


def test_protocol_config_fields(config):
    assert config.protocol_version == "pgp-0-v0.1"
    assert config.status == "draft"
    assert "day 14" in config.freeze_target
    assert config.hardware_trial_minimum == 5
    assert config.sim_trial_minimum == 20
    assert config.time_budget_s == 90
    assert config.conditions == ("nominal", "P1", "P2", "P3", "P4", "P5", "P6")
    assert config.policy_ids() == ("ACT", "SmolVLA", "pi0.5", "GR00T N1.x")
    assert [policy.name for policy in config.policies] == [
        "ACT",
        "SmolVLA",
        "π0.5",
        "GR00T N1.x",
    ]
    assert config.source_doc == "docs/pgp-0/protocol-draft-v0.1.md"


def test_planned_arms_and_policy_notes_in_protocol_yaml(repo_root):
    raw = _raw_config(repo_root, "protocol.v0.1.yaml")
    assert raw["arms"]["primary"]["id"] == "SO-101"
    assert raw["arms"]["primary"]["role"] == "primary"
    assert raw["arms"]["second"]["preferred"] == "SO-101"
    assert "Reachy Mini Lite" in raw["arms"]["second"]["fallback"]
    assert "never pooled" in raw["arms"]["reporting"]
    assert raw["policies_alternative_allowed"] is True
    assert raw["evaluation"]["composite_score"] is False
    assert raw["evaluation"]["double_labelling_fraction"] == 0.10
    assert raw["evaluation"]["sim_or_hw"] == ["sim", "hw"]


@pytest.mark.parametrize(
    "filename",
    [
        "protocol.v0.1.yaml",
        "tasks.v0.1.yaml",
        "perturbations.v0.1.yaml",
        "failure-taxonomy.v0.1.yaml",
    ],
)
def test_all_configs_marked_draft(repo_root, filename):
    raw = _raw_config(repo_root, filename)
    assert raw["status"] == "draft"
    assert raw["protocol_version"] == "pgp-0-v0.1"
    assert "day 14" in str(raw["freeze_target"])


def test_loader_cross_check_rejects_mismatched_conditions(tmp_path, repo_root):
    from pgp.config import ConfigError, load_protocol

    config_dir = tmp_path / "pgp-0"
    config_dir.mkdir()
    for name in (
        "protocol.v0.1.yaml",
        "tasks.v0.1.yaml",
        "perturbations.v0.1.yaml",
        "failure-taxonomy.v0.1.yaml",
    ):
        text = (repo_root / "configs" / "pgp-0" / name).read_text(encoding="utf-8")
        if name == "protocol.v0.1.yaml":
            text = text.replace("  - P6\n", "")
        (config_dir / name).write_text(text, encoding="utf-8")
    with pytest.raises(ConfigError, match="conditions"):
        load_protocol(config_dir)


def test_open_items_mirror_protocol_section_9(repo_root):
    protocol_lines = [
        line.strip()
        for line in (repo_root / "docs" / "pgp-0" / "protocol-draft-v0.1.md")
        .read_text(encoding="utf-8")
        .splitlines()
        if line.strip().startswith("- [ ]")
    ]
    open_items_lines = [
        line.strip()
        for line in (repo_root / "docs" / "pgp-0" / "open-items.md")
        .read_text(encoding="utf-8")
        .splitlines()
        if line.strip().startswith("- [")
    ]
    assert len(protocol_lines) == 8
    assert open_items_lines == protocol_lines
    assert all("[x]" not in line.lower() for line in open_items_lines)
