"""Condition, reset and perturbation descriptors for PGP-0 (draft v0.1).

Descriptors are plain data passed to ``Policy.reset`` so a policy or runner can
prepare for a trial without re-reading the YAML configs.
"""

from __future__ import annotations

from dataclasses import dataclass

from .config import ProtocolConfig

NOMINAL_CONDITION = "nominal"


@dataclass(frozen=True)
class PerturbationDescriptor:
    code: str
    name: str
    sim_instruction: str
    hardware_instruction: str
    params_ref: str
    na_for_policies: tuple[str, ...] = ()

    def is_na_for(self, policy_id: str) -> bool:
        return policy_id in self.na_for_policies


@dataclass(frozen=True)
class ResetDescriptor:
    """Fixed reset procedure between trials (protocol §4 notes)."""

    condition: str
    perturbation: PerturbationDescriptor | None
    objects_back_to_start: bool = True
    distractors_unchanged: bool = True
    camera_and_lighting_reverified: bool = True
    arm_home_pose: str = "home"
    checklist: tuple[str, ...] = (
        "Objects back to start",
        "Distractors unchanged",
        "Camera and lighting re-verified",
        "Arm at home pose",
    )


def perturbation_params_ref(condition: str) -> str:
    """Reference string stored in episode records' ``perturbation_params_ref``."""
    if condition == NOMINAL_CONDITION:
        return NOMINAL_CONDITION
    return f"configs/pgp-0/perturbations.v0.1.yaml#{condition}"


def perturbation_descriptors(
    config: ProtocolConfig,
) -> dict[str, PerturbationDescriptor]:
    """Return descriptors for P1–P6 keyed by code."""
    descriptors: dict[str, PerturbationDescriptor] = {}
    for perturbation in config.perturbations:
        descriptors[perturbation.id] = PerturbationDescriptor(
            code=perturbation.id,
            name=perturbation.name,
            sim_instruction=perturbation.sim,
            hardware_instruction=perturbation.hardware,
            params_ref=perturbation_params_ref(perturbation.id),
            na_for_policies=(
                config.p5_na_for_policies if perturbation.id == "P5" else ()
            ),
        )
    return descriptors


def reset_descriptor(condition: str, config: ProtocolConfig) -> ResetDescriptor:
    """Return the reset + perturbation descriptor for a condition."""
    if condition not in config.conditions:
        raise ValueError(
            f"unknown condition {condition!r}; expected one of {config.conditions}"
        )
    if condition == NOMINAL_CONDITION:
        return ResetDescriptor(condition=condition, perturbation=None)
    perturbation = perturbation_descriptors(config)[condition]
    return ResetDescriptor(condition=condition, perturbation=perturbation)
