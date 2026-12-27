"""Schema validation for PGP-0 flight-recorder records.

Validates episode records against ``schema/pgp-0-episode.schema.json`` and
stream records against ``schema/pgp-0-stream.schema.json`` (JSON Schema 2020-12).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from .paths import schema_dir

SCHEMA_FILES = {
    "episode": "pgp-0-episode.schema.json",
    "stream": "pgp-0-stream.schema.json",
}


@dataclass(frozen=True)
class ValidationReport:
    path: Path
    kind: str
    records: int
    invalid: int
    errors: tuple[str, ...]

    @property
    def ok(self) -> bool:
        return self.invalid == 0


def _resolved_schema_path(kind: str, schema_override: str | Path | None) -> Path:
    if kind not in SCHEMA_FILES:
        raise ValueError(f"unknown record kind {kind!r}; expected one of {sorted(SCHEMA_FILES)}")
    return schema_dir(schema_override) / SCHEMA_FILES[kind]


@lru_cache(maxsize=None)
def _load_schema_cached(path_str: str) -> dict[str, Any]:
    path = Path(path_str)
    schema = json.loads(path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return schema


def load_schema(kind: str, schema_override: str | Path | None = None) -> dict[str, Any]:
    """Load and self-check a PGP-0 JSON Schema (``episode`` or ``stream``)."""
    path = _resolved_schema_path(kind, schema_override)
    return _load_schema_cached(str(path))


@lru_cache(maxsize=None)
def _validator_for(path_str: str) -> Draft202012Validator:
    schema = _load_schema_cached(path_str)
    return Draft202012Validator(schema)


def _format_error(error: Any) -> str:
    location = "/".join(str(part) for part in error.absolute_path)
    return f"{location or '<root>'}: {error.message}"


def _validate_record(record: Any, kind: str, schema_override: str | Path | None) -> list[str]:
    path = str(_resolved_schema_path(kind, schema_override))
    validator = _validator_for(path)
    errors = sorted(validator.iter_errors(record), key=lambda e: (list(map(str, e.absolute_path)), e.message))
    return [_format_error(error) for error in errors]


def validate_episode(
    record: Any, schema_override: str | Path | None = None
) -> list[str]:
    """Return a list of schema violations for one episode record (empty = valid)."""
    return _validate_record(record, "episode", schema_override)


def validate_stream_record(
    record: Any, schema_override: str | Path | None = None
) -> list[str]:
    """Return a list of schema violations for one stream record (empty = valid)."""
    return _validate_record(record, "stream", schema_override)


def validate_record(
    record: Any,
    kind: str = "episode",
    schema_override: str | Path | None = None,
) -> list[str]:
    """Return a list of schema violations for a record of the given kind."""
    if kind not in SCHEMA_FILES:
        raise ValueError(f"unknown record kind {kind!r}; expected one of {sorted(SCHEMA_FILES)}")
    return _validate_record(record, kind, schema_override)


def validate_jsonl(
    path: str | Path,
    kind: str = "episode",
    schema_override: str | Path | None = None,
) -> ValidationReport:
    """Validate every non-empty line of a JSONL file against the chosen schema."""
    source = Path(path)
    if kind not in SCHEMA_FILES:
        raise ValueError(f"unknown record kind {kind!r}; expected one of {sorted(SCHEMA_FILES)}")
    if not source.is_file():
        return ValidationReport(
            path=source,
            kind=kind,
            records=0,
            invalid=1,
            errors=(f"{source}: file not found",),
        )

    records = 0
    invalid = 0
    errors: list[str] = []
    with source.open("r", encoding="utf-8") as handle:
        for line_number, raw_line in enumerate(handle, start=1):
            if not raw_line.strip():
                continue
            records += 1
            try:
                record = json.loads(raw_line)
            except json.JSONDecodeError as exc:
                invalid += 1
                errors.append(f"line {line_number}: invalid JSON: {exc.msg}")
                continue
            problems = validate_record(record, kind, schema_override)
            if problems:
                invalid += 1
                for problem in problems:
                    errors.append(f"line {line_number}: {problem}")
    return ValidationReport(
        path=source,
        kind=kind,
        records=records,
        invalid=invalid,
        errors=tuple(errors),
    )
