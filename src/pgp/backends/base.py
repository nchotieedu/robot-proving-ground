"""Backend protocol and rollout data types."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol as TypingProtocol, runtime_checkable

from ..conditions import PerturbationDescriptor, ResetDescriptor
from ..policy import Policy


@dataclass(frozen=True)
class RolloutContext:
    """Everything a backend needs to roll out one episode."""

    episode_id: str
    run_id: str
    arm_id: str
    policy_id: str
    policy_checkpoint: str
    task_id: str
    task_name: str
    condition: str
    seed: int
    trial_index: int
    time_budget_s: float
    instruction_text: str | None = None
    instruction_variant: int | None = None
    reset: ResetDescriptor | None = None
    perturbation: PerturbationDescriptor | None = None


@dataclass(frozen=True)
class RolloutResult:
    """Outcome and per-timestep stream records of one rollout."""

    success: bool
    failure_label_primary: str | None
    failure_label_secondary: str | None
    time_to_success_s: float | None
    stream_records: tuple[dict[str, Any], ...]


@runtime_checkable
class SimBackend(TypingProtocol):
    """Interface a sim backend must expose to the smoke runner."""

    name: str
    is_placeholder: bool

    def rollout(self, *, policy: Policy, context: RolloutContext) -> RolloutResult:
        """Reset the policy for this episode, roll it out and return the outcome."""
        ...
