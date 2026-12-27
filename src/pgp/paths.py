"""Locate repository data directories (configs and schemas)."""

from __future__ import annotations

import os
from pathlib import Path


def _is_repo_root(path: Path) -> bool:
    return (path / "configs" / "pgp-0").is_dir() and (path / "schema").is_dir()


def repo_root(start: str | Path | None = None) -> Path:
    """Return the repository root that contains ``configs/pgp-0`` and ``schema/``.

    Resolution order: ``PGP_ROOT`` environment variable, then ``start`` and its
    parents, then the package location and its parents, then the current working
    directory and its parents. Raises ``FileNotFoundError`` when nothing matches.
    """
    env = os.environ.get("PGP_ROOT")
    if env:
        root = Path(env).expanduser().resolve()
        if not _is_repo_root(root):
            raise FileNotFoundError(
                f"PGP_ROOT={env!r} does not contain configs/pgp-0 and schema/"
            )
        return root

    candidates: list[Path] = []
    if start is not None:
        p = Path(start).expanduser().resolve()
        candidates.extend([p, *p.parents])
    here = Path(__file__).resolve()
    candidates.extend([*here.parents])
    cwd = Path.cwd().resolve()
    candidates.extend([cwd, *cwd.parents])

    seen: set[Path] = set()
    for candidate in candidates:
        if candidate in seen:
            continue
        seen.add(candidate)
        if _is_repo_root(candidate):
            return candidate
    raise FileNotFoundError(
        "Could not locate repository root containing configs/pgp-0 and schema/; "
        "set PGP_ROOT to the repository root."
    )


def config_dir(override: str | Path | None = None) -> Path:
    if override is not None:
        return Path(override).expanduser().resolve()
    return repo_root() / "configs" / "pgp-0"


def schema_dir(override: str | Path | None = None) -> Path:
    if override is not None:
        return Path(override).expanduser().resolve()
    return repo_root() / "schema"
