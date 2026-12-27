from __future__ import annotations

import pytest

from pgp.seeding import (
    SEED_MODULUS,
    canonical_seed_payload,
    derive_seed,
)

BASE = {
    "run_id": "run-1",
    "arm_id": "SO-101",
    "policy_id": "ACT",
    "task_id": "T1",
    "condition": "nominal",
    "trial_index": 0,
}


def test_known_vector_pinned():
    assert canonical_seed_payload(**BASE) == (
        '{"arm_id":"SO-101","condition":"nominal","policy_id":"ACT",'
        '"run_id":"run-1","task_id":"T1","trial_index":0}'
    )
    assert derive_seed(**BASE) == 1447922762


def test_seed_is_deterministic_across_calls():
    first = derive_seed("run-1", "SO-101", "ACT", "T1", "nominal", 0)
    second = derive_seed("run-1", "SO-101", "ACT", "T1", "nominal", 0)
    assert first == second
    assert isinstance(first, int)


@pytest.mark.parametrize(
    "field,value",
    [
        ("run_id", "run-2"),
        ("arm_id", "SO-101-replica"),
        ("policy_id", "SmolVLA"),
        ("task_id", "T2"),
        ("condition", "P1"),
        ("trial_index", 1),
    ],
)
def test_changing_any_coordinate_changes_the_seed(field, value):
    changed = dict(BASE)
    changed[field] = value
    assert derive_seed(**changed) != derive_seed(**BASE)


def test_seed_range_and_unicode_policy_id():
    for trial_index in range(50):
        seed = derive_seed("run-1", "SO-101", "π0.5", "T10", "P6", trial_index)
        assert 0 <= seed < SEED_MODULUS
    assert derive_seed("run-1", "SO-101", "π0.5", "T1", "nominal", 0) == derive_seed(
        "run-1", "SO-101", "π0.5", "T1", "nominal", 0
    )


def test_invalid_inputs_raise():
    with pytest.raises(ValueError):
        derive_seed("", "SO-101", "ACT", "T1", "nominal", 0)
    with pytest.raises(ValueError):
        derive_seed("run-1", "SO-101", "ACT", "T1", "nominal", -1)
    with pytest.raises(ValueError):
        derive_seed("run-1", "SO-101", "ACT", "T1", "nominal", True)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        derive_seed("run-1", "", "ACT", "T1", "nominal", 0)
