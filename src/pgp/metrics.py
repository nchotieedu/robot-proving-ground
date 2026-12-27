"""PGP-0 metrics helpers (protocol draft v0.1, section 5).

Descriptive benchmark estimates only: Wilson 95% intervals for proportions,
reliability retention (perturbed ÷ nominal, undefined when nominal is zero) and
a bootstrap interval for retention over trials.
"""

from __future__ import annotations

import math
import random

# Two-sided 95% normal quantile.
Z_95 = 1.959963984540054


def wilson_interval(successes: int, n: int, z: float = Z_95) -> tuple[float, float]:
    """Return the Wilson score interval for ``successes`` out of ``n`` trials."""
    if isinstance(n, bool) or not isinstance(n, int) or n <= 0:
        raise ValueError("n must be a positive integer")
    if isinstance(successes, bool) or not isinstance(successes, int):
        raise ValueError("successes must be an integer")
    if successes < 0 or successes > n:
        raise ValueError("successes must satisfy 0 <= successes <= n")
    p = successes / n
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    half = z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * n)) / n) / denom
    # Clamp to [0, 1] and guard against floating-point drift at p = 0 or p = 1.
    low = max(0.0, min(center - half, p))
    high = min(1.0, max(center + half, p))
    return (low, high)


def retention(nominal_rate: float, perturbed_rate: float) -> float | None:
    """Return ``perturbed_rate / nominal_rate`` or ``None`` when nominal is zero.

    Protocol §5: if ``s_nom = 0`` report "undefined" and do not impute.
    """
    for name, value in (("nominal_rate", nominal_rate), ("perturbed_rate", perturbed_rate)):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{name} must be a number")
        if not 0.0 <= float(value) <= 1.0:
            raise ValueError(f"{name} must be between 0 and 1")
    if nominal_rate == 0:
        return None
    return float(perturbed_rate) / float(nominal_rate)


def _quantile(sorted_values: list[float], q: float) -> float:
    """Linear-interpolated quantile of a non-empty sorted list."""
    if not sorted_values:
        raise ValueError("cannot take a quantile of an empty list")
    if len(sorted_values) == 1:
        return sorted_values[0]
    position = q * (len(sorted_values) - 1)
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return sorted_values[lower]
    weight = position - lower
    return sorted_values[lower] * (1.0 - weight) + sorted_values[upper] * weight


def bootstrap_retention_interval(
    nominal_successes: int,
    nominal_n: int,
    perturbed_successes: int,
    perturbed_n: int,
    *,
    resamples: int = 2000,
    seed: int = 0,
    confidence: float = 0.95,
) -> tuple[float, float] | None:
    """Bootstrap percentile interval for retention over trials (protocol §5).

    Resamples successes binomially from the observed per-condition rates.
    Resamples where the nominal success rate is zero are undefined and dropped,
    matching the no-imputation rule. Returns ``None`` when the observed nominal
    success rate is zero or no valid resamples remain.
    """
    for name, successes, n in (
        ("nominal", nominal_successes, nominal_n),
        ("perturbed", perturbed_successes, perturbed_n),
    ):
        if isinstance(n, bool) or not isinstance(n, int) or n <= 0:
            raise ValueError(f"{name}_n must be a positive integer")
        if (
            isinstance(successes, bool)
            or not isinstance(successes, int)
            or not 0 <= successes <= n
        ):
            raise ValueError(f"{name}_successes must satisfy 0 <= successes <= n")
    if isinstance(resamples, bool) or not isinstance(resamples, int) or resamples < 1:
        raise ValueError("resamples must be a positive integer")
    if not 0.0 < confidence < 1.0:
        raise ValueError("confidence must be between 0 and 1")
    if nominal_successes == 0:
        return None

    p_nom = nominal_successes / nominal_n
    p_pert = perturbed_successes / perturbed_n
    rng = random.Random(seed)
    ratios: list[float] = []
    for _ in range(resamples):
        nom_k = sum(1 for _ in range(nominal_n) if rng.random() < p_nom)
        pert_k = sum(1 for _ in range(perturbed_n) if rng.random() < p_pert)
        if nom_k == 0:
            continue
        ratios.append((pert_k / perturbed_n) / (nom_k / nominal_n))
    if not ratios:
        return None
    ratios.sort()
    alpha = 1.0 - confidence
    return (_quantile(ratios, alpha / 2.0), _quantile(ratios, 1.0 - alpha / 2.0))
