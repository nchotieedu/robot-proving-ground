"""Deterministic stdlib-only placeholder backend for the sim smoke path.

THIS IS A PIPELINE SMOKE PLACEHOLDER.
It is NOT MuJoCo physics, it does NOT simulate any robot, task or perturbation,
and its outcomes are NOT benchmark data. It exists only to exercise the full
harness pipeline end to end:

    seeds -> conditions/descriptors -> Policy.reset/act rollouts -> failure
    labels -> JSONL records -> schema validation -> summary

Outcomes are synthesized deterministically from the derived seed using simple,
arbitrary success probabilities per condition (``PLACEHOLDER_SUCCESS_RATES``)
so that the smoke run produces both successes and labelled failures. Those
numbers are placeholder weights, not empirical estimates.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from ..policy import Observation, Policy, ResetContext
from ..records import build_stream_record
from .base import RolloutContext, RolloutResult

# Arbitrary placeholder weights chosen only to exercise success/failure paths.
# NOT empirical estimates and NOT benchmark data.
PLACEHOLDER_SUCCESS_RATES: dict[str, float] = {
    "nominal": 0.84,
    "P1": 0.72,
    "P2": 0.66,
    "P3": 0.60,
    "P4": 0.58,
    "P5": 0.55,
    "P6": 0.48,
}

# Arbitrary placeholder label weights for synthesized failures (sum to 1.0).
FAILURE_LABEL_WEIGHTS: dict[str, float] = {
    "NO_GRASP": 0.18,
    "SLIP_DROP": 0.14,
    "WRONG_OBJECT": 0.10,
    "MISPLACE": 0.18,
    "COLLISION": 0.10,
    "INCOMPLETE_TIMEOUT": 0.20,
    "SYSTEM_FAULT": 0.10,
}
P6_EXTRA_WEIGHTS: dict[str, float] = {"EXTERNAL_INTERRUPT": 0.30}

PLACEHOLDER_SECONDARY_LABEL_PROBABILITY = 0.15
PLACEHOLDER_STREAM_PERIOD_MS = 250
PLACEHOLDER_JOINT_COUNT = 6


class PlaceholderPolicy(Policy):
    """Deterministic stdlib-only dummy policy for the pipeline smoke path.

    It holds no learned weights and has no notion of any task. ``act`` returns a
    small deterministic perturbation of the observed joint state.
    """

    policy_id = "placeholder-policy"

    def __init__(self) -> None:
        self._context: ResetContext | None = None
        self._step = 0

    def reset(self, context: ResetContext) -> None:
        self._context = context
        self._step = 0

    def act(self, observation: Observation) -> list[float]:
        if self._context is None:
            raise RuntimeError("PlaceholderPolicy.act called before reset")
        seed = self._context.seed
        bump = (((seed >> (self._step % 16)) & 0xFF) / 255.0) - 0.5
        action = [round(value + 0.02 * bump, 4) for value in observation.joint_state]
        self._step += 1
        return action


@dataclass(frozen=True)
class _SynthesizedOutcome:
    success: bool
    failure_label_primary: str | None
    failure_label_secondary: str | None
    time_to_success_s: float | None


def _synthesize_outcome(context: RolloutContext) -> _SynthesizedOutcome:
    """Synthesize a deterministic placeholder outcome from the episode seed."""
    rate = PLACEHOLDER_SUCCESS_RATES.get(context.condition)
    if rate is None:
        raise ValueError(f"unknown condition: {context.condition!r}")
    rng = random.Random(context.seed)
    if rng.random() < rate:
        time_to_success_s = round(rng.uniform(6.0, 45.0), 2)
        return _SynthesizedOutcome(True, None, None, time_to_success_s)

    labels = list(FAILURE_LABEL_WEIGHTS)
    weights = list(FAILURE_LABEL_WEIGHTS.values())
    if context.condition == "P6":
        for label, weight in P6_EXTRA_WEIGHTS.items():
            labels.append(label)
            weights.append(weight)
    primary = rng.choices(labels, weights=weights, k=1)[0]
    secondary: str | None = None
    if rng.random() < PLACEHOLDER_SECONDARY_LABEL_PROBABILITY:
        secondary = rng.choice([label for label in labels if label != primary])
    return _SynthesizedOutcome(False, primary, secondary, None)


class PlaceholderBackend:
    """Deterministic pipeline-smoke backend; NOT a physics simulator."""

    name = "placeholder-pipeline-smoke"
    is_placeholder = True

    def rollout(self, *, policy: Policy, context: RolloutContext) -> RolloutResult:
        policy.reset(
            ResetContext(
                task_id=context.task_id,
                condition=context.condition,
                seed=context.seed,
                trial_index=context.trial_index,
                arm_id=context.arm_id,
                policy_id=context.policy_id,
                instruction_text=context.instruction_text,
                instruction_variant=context.instruction_variant,
                reset=context.reset,
                perturbation=context.perturbation,
            )
        )
        outcome = _synthesize_outcome(context)
        stream_rng = random.Random(context.seed ^ 0x9E3779B9)
        steps = 4 + stream_rng.randrange(4)
        joint_state = [
            round(stream_rng.uniform(-0.5, 0.5), 4)
            for _ in range(PLACEHOLDER_JOINT_COUNT)
        ]
        stream_records = []
        for step in range(steps):
            obs = Observation(
                t_ms=step * PLACEHOLDER_STREAM_PERIOD_MS,
                joint_state=tuple(joint_state),
                frame_refs=(f"placeholder://no-render/{context.episode_id}/{step:04d}",),
            )
            action = [float(value) for value in policy.act(obs)]
            joint_state = [
                round(max(-1.0, min(1.0, value + 0.05 * delta)), 4)
                for value, delta in zip(joint_state, action)
            ]
            final_step = step == steps - 1
            stream_records.append(
                build_stream_record(
                    t=obs.t_ms,
                    frame_refs=obs.frame_refs,
                    joint_state=obs.joint_state,
                    action=action,
                    reward=1.0 if (final_step and outcome.success) else 0.0,
                    success=bool(outcome.success) if final_step else False,
                )
            )
        return RolloutResult(
            success=outcome.success,
            failure_label_primary=outcome.failure_label_primary,
            failure_label_secondary=outcome.failure_label_secondary,
            time_to_success_s=outcome.time_to_success_s,
            stream_records=tuple(stream_records),
        )
