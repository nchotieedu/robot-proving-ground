"""Deterministic, cross-platform seed derivation for PGP-0 trials.

Seeds are derived only from the trial coordinates and ``hashlib`` (SHA-256), so
they do not depend on Python's randomised ``hash()``, platform, or process.
"""

from __future__ import annotations

import hashlib
import json

SEED_BITS = 32
SEED_MODULUS = 1 << SEED_BITS


def canonical_seed_payload(
    run_id: str,
    arm_id: str,
    policy_id: str,
    task_id: str,
    condition: str,
    trial_index: int,
) -> str:
    """Return the canonical UTF-8 JSON payload hashed to derive a seed."""
    fields = {
        "run_id": run_id,
        "arm_id": arm_id,
        "policy_id": policy_id,
        "task_id": task_id,
        "condition": condition,
        "trial_index": trial_index,
    }
    for key in ("run_id", "arm_id", "policy_id", "task_id", "condition"):
        value = fields[key]
        if not isinstance(value, str) or not value:
            raise ValueError(f"{key} must be a non-empty string")
    if isinstance(trial_index, bool) or not isinstance(trial_index, int) or trial_index < 0:
        raise ValueError("trial_index must be a non-negative integer")
    return json.dumps(fields, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def derive_seed(
    run_id: str,
    arm_id: str,
    policy_id: str,
    task_id: str,
    condition: str,
    trial_index: int,
) -> int:
    """Derive a 32-bit unsigned seed from the trial coordinates via SHA-256.

    The same inputs always produce the same seed on any platform; changing any
    single field changes the seed.
    """
    payload = canonical_seed_payload(
        run_id, arm_id, policy_id, task_id, condition, trial_index
    )
    digest = hashlib.sha256(payload.encode("utf-8")).digest()
    return int.from_bytes(digest[:4], "big")
