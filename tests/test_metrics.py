from __future__ import annotations

import pytest

from pgp.metrics import (
    bootstrap_retention_interval,
    retention,
    wilson_interval,
)


@pytest.mark.parametrize(
    "successes,n,expected_low,expected_high",
    [
        (0, 10, 0.0, 0.2775328),
        (1, 10, 0.0178762, 0.4041500),
        (5, 10, 0.2365931, 0.7634069),
        (8, 10, 0.4901625, 0.9433178),
        (10, 10, 0.7224672, 1.0),
        (0, 5, 0.0, 0.4344825),
        (5, 5, 0.5655175, 1.0),
        (3, 20, 0.0523687, 0.3604189),
    ],
)
def test_wilson_interval_known_values(successes, n, expected_low, expected_high):
    low, high = wilson_interval(successes, n)
    assert low == pytest.approx(expected_low, abs=1e-6)
    assert high == pytest.approx(expected_high, abs=1e-6)


def test_wilson_interval_properties():
    for n in (1, 5, 10, 20, 100):
        for k in range(n + 1):
            low, high = wilson_interval(k, n)
            p = k / n
            assert 0.0 <= low <= p <= high <= 1.0
    wide = wilson_interval(8, 10)
    narrow = wilson_interval(80, 100)
    assert (narrow[1] - narrow[0]) < (wide[1] - wide[0])
    assert wilson_interval(0, 10)[0] == 0.0
    assert wilson_interval(10, 10)[1] == pytest.approx(1.0)


@pytest.mark.parametrize(
    "successes,n",
    [(-1, 10), (11, 10), (0, 0), (0, -5), (1.5, 10), (True, 10), (1, 2.5)],
)
def test_wilson_interval_invalid_inputs(successes, n):
    with pytest.raises(ValueError):
        wilson_interval(successes, n)


def test_retention_basic_and_undefined():
    assert retention(0.8, 0.6) == pytest.approx(0.75)
    assert retention(1.0, 0.5) == pytest.approx(0.5)
    assert retention(0.5, 0.5) == pytest.approx(1.0)
    assert retention(0.8, 0.0) == 0.0
    # Protocol §5: undefined when nominal is zero; never imputed.
    assert retention(0.0, 0.5) is None
    assert retention(0.0, 0.0) is None


@pytest.mark.parametrize(
    "nominal,perturbed",
    [(-0.1, 0.5), (0.5, 1.1), (1.2, 0.5), ("0.5", 0.5), (0.5, True)],
)
def test_retention_invalid_inputs(nominal, perturbed):
    with pytest.raises(ValueError):
        retention(nominal, perturbed)


def test_bootstrap_retention_interval_is_deterministic_and_brackets_point_estimate():
    first = bootstrap_retention_interval(8, 10, 5, 10, resamples=500, seed=7)
    second = bootstrap_retention_interval(8, 10, 5, 10, resamples=500, seed=7)
    assert first == second
    assert first is not None
    low, high = first
    assert 0.0 <= low <= high
    assert low <= retention(0.8, 0.5) <= high


def test_bootstrap_retention_interval_undefined_and_zero_cases():
    assert bootstrap_retention_interval(0, 10, 5, 10) is None
    assert bootstrap_retention_interval(8, 10, 0, 10) == (0.0, 0.0)


@pytest.mark.parametrize(
    "args",
    [
        (-1, 10, 5, 10),
        (11, 10, 5, 10),
        (8, 0, 5, 10),
        (8, 10, 5, 0),
    ],
)
def test_bootstrap_retention_interval_invalid_inputs(args):
    with pytest.raises(ValueError):
        bootstrap_retention_interval(*args)
