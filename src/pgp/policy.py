"""Minimal policy interface (reset/act) for the Reliability Harness."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from .conditions import PerturbationDescriptor, ResetDescriptor


@dataclass(frozen=True)
class Observation:
    """Observation passed to ``Policy.act``."""

    t_ms: int
    joint_state: tuple[float, ...]
    frame_refs: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "t": self.t_ms,
            "obs": {
                "frame_refs": list(self.frame_refs),
                "joint_state": list(self.joint_state),
            },
        }


@dataclass(frozen=True)
class ResetContext:
    """Episode context passed to ``Policy.reset`` before every trial."""

    task_id: str
    condition: str
    seed: int
    trial_index: int
    arm_id: str = ""
    policy_id: str = ""
    instruction_text: str | None = None
    instruction_variant: int | None = None
    reset: ResetDescriptor | None = None
    perturbation: PerturbationDescriptor | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "condition": self.condition,
            "seed": self.seed,
            "trial_index": self.trial_index,
            "arm_id": self.arm_id,
            "policy_id": self.policy_id,
            "instruction_text": self.instruction_text,
            "instruction_variant": self.instruction_variant,
            "perturbation": None if self.perturbation is None else self.perturbation.code,
        }


class Policy(ABC):
    """Policy interface: ``reset`` before each episode, ``act`` each timestep.

    Concrete policies must be deterministic given the reset context's seed.
    """

    policy_id: str = "unnamed-policy"

    @abstractmethod
    def reset(self, context: ResetContext) -> None:
        """Reset internal state for a new episode."""

    @abstractmethod
    def act(self, observation: Observation) -> Sequence[float]:
        """Return the action vector for the given observation."""
