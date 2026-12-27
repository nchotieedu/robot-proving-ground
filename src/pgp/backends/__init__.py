"""Simulation backends for the PGP-0 reliability harness.

Only the deterministic pipeline smoke placeholder exists in this scaffold.
The MuJoCo backend is not implemented yet (workstream B / E).
"""

from .base import RolloutContext, RolloutResult, SimBackend
from .placeholder import PlaceholderBackend, PlaceholderPolicy

__all__ = [
    "PlaceholderBackend",
    "PlaceholderPolicy",
    "RolloutContext",
    "RolloutResult",
    "SimBackend",
]
