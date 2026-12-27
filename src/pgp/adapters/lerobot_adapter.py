"""LeRobot-compatible adapter seam (documented stub, not an integration).

Real LeRobot policy loading belongs to workstream E (policy bring-up) and
requires the optional ``lerobot`` extra::

    pip install -e ".[lerobot]"

The default install, the sim smoke path and CI never import ``lerobot``. This
module only names the seam and the mapping a real adapter must implement:

- ``Policy.reset(context)``: select the checkpoint, reset the LeRobot policy's
  internal state, apply the instruction text and P5 variant, and pass the
  ``ResetDescriptor`` (objects back to start, distractors unchanged,
  camera/lighting re-verified, arm home pose) to the LeRobot environment.
- ``Policy.act(observation)``: convert ``Observation.frame_refs`` (camera
  frames) and ``Observation.joint_state`` into LeRobot's observation dict keys,
  call the policy's action selection, and return the action vector in the arm's
  joint order.
- Record the checkpoint id in the episode record's ``policy_checkpoint`` field
  and the policy id in ``policy_id``.

Until workstream E wires these methods, calling them raises
``NotImplementedError`` on purpose: there is no fake integration here.
"""

from __future__ import annotations

from ..policy import Observation, Policy, ResetContext


class LeRobotAdapter(Policy):
    """Seam for a LeRobot-compatible policy; methods are intentionally unimplemented."""

    def __init__(self, *, policy_id: str, checkpoint: str, device: str = "cpu") -> None:
        if not policy_id or not checkpoint:
            raise ValueError("policy_id and checkpoint must be non-empty")
        self.policy_id = policy_id
        self.checkpoint = checkpoint
        self.device = device

    def reset(self, context: ResetContext) -> None:
        raise NotImplementedError(
            "LeRobotAdapter is a documented seam, not a working integration: "
            "wire the checkpoint loader and LeRobot reset in workstream E "
            "(see src/pgp/adapters/lerobot_adapter.py)."
        )

    def act(self, observation: Observation) -> list[float]:
        raise NotImplementedError(
            "LeRobotAdapter is a documented seam, not a working integration: "
            "wire LeRobot observation/action mapping in workstream E "
            "(see src/pgp/adapters/lerobot_adapter.py)."
        )


def require_lerobot() -> None:
    """Check for the optional LeRobot extra and explain that the seam is a stub."""
    try:
        import lerobot  # noqa: F401
    except ImportError as exc:
        raise ImportError(
            'LeRobot is an optional extra: pip install -e ".[lerobot]"'
        ) from exc
    raise NotImplementedError(
        "lerobot is installed, but the PGP-0 LeRobot adapter is still a documented "
        "seam; implement it in workstream E (src/pgp/adapters/lerobot_adapter.py)."
    )
