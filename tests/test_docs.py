from __future__ import annotations

import re
import tomllib

import yaml

SECRET_PATTERNS = [
    re.compile(r"gho_[A-Za-z0-9]{20,}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
]


def test_readme_required_content(repo_root):
    text = (repo_root / "README.md").read_text(encoding="utf-8")
    required = [
        "When the world moves — camera shifted, lights dimmed, clutter added, object swapped, instruction reworded, someone reaches in",
        "PGP-0 v0.1 is a draft; tasks/parameters freeze at day 14; nothing here is a benchmark result yet.",
        "safety certification",
        "Machinery Regulation",
        "AI Act",
        "partner",
        "No new simulators",
        "Apache-2.0",
        "CC-BY-4.0",
        "LICENSE-DATA",
        "docs/pgp-0/protocol-draft-v0.1.md",
        "docs/pgp-0/open-items.md",
        "docs/bench/30-day-bench-plan.md",
        "python -m pytest",
        "python -m pgp run-sim --smoke",
        "make sim-smoke",
        "NOT MuJoCo physics",
        "NOT benchmark data",
        "status: draft",
        "LeRobot",
        "Reliability Harness",
    ]
    for phrase in required:
        assert phrase in text, f"README.md is missing: {phrase!r}"
    assert "Code" in text and "Data and documentation" in text


def test_protocol_doc_has_provenance_header(repo_root):
    text = (repo_root / "docs" / "pgp-0" / "protocol-draft-v0.1.md").read_text(
        encoding="utf-8"
    )
    lines = text.splitlines()
    assert lines[0].startswith("> Provenance:")
    assert "pgp-0-protocol-draft-v0.1-2026-12-27.md" in lines[0]
    assert "27 December 2026" in lines[0]
    assert "draft" in lines[0]
    assert lines[1] == ""
    assert lines[2] == "# PGP-0 — Robot Proving Ground protocol, draft v0.1"
    assert "## 7. Flight-recorder log schema" in text
    assert "## 9. Open items to freeze by day 14" in text


def test_bench_plan_doc_has_provenance_header(repo_root):
    text = (repo_root / "docs" / "bench" / "30-day-bench-plan.md").read_text(
        encoding="utf-8"
    )
    lines = text.splitlines()
    assert lines[0].startswith("> Provenance:")
    assert "robot-proving-ground-30-day-bench-plan-2026-12-27.md" in lines[0]
    assert "27 December 2026" in lines[0]
    assert lines[1] == ""
    assert lines[2] == "# The Robot Proving Ground — 30-day bench pilot plan (v0)"
    assert "## 3. Workstreams and owners" in text


def test_licence_files(repo_root):
    apache = (repo_root / "LICENSE").read_text(encoding="utf-8")
    cc_by = (repo_root / "LICENSE-DATA").read_text(encoding="utf-8")
    assert "Apache License" in apache and "Version 2.0" in apache
    assert "Attribution 4.0 International" in cc_by


def test_pyproject_pins_light_dependencies(repo_root):
    project = tomllib.loads((repo_root / "pyproject.toml").read_text(encoding="utf-8"))
    dependencies = project["project"]["dependencies"]
    names = {dep.split("==")[0].lower() for dep in dependencies}
    assert names == {"pyyaml", "jsonschema"}
    assert all("==" in dep for dep in dependencies)
    dev = project["project"]["optional-dependencies"]["dev"]
    assert any(dep.startswith("pytest==") for dep in dev)
    optional = project["project"]["optional-dependencies"]
    for extra in ("mujoco", "lerobot"):
        assert extra in optional
        assert all("==" in dep for dep in optional[extra])
    for dep in dependencies + dev:
        assert "mujoco" not in dep.lower()
        assert "lerobot" not in dep.lower()
    assert project["project"]["requires-python"] == ">=3.11"


def test_ci_workflow_runs_tests_and_smoke(repo_root):
    path = repo_root / ".github" / "workflows" / "ci.yml"
    text = path.read_text(encoding="utf-8")
    workflow = yaml.safe_load(text)
    job = workflow["jobs"]["test"]
    steps = job["steps"]
    commands = "\n".join(step.get("run", "") for step in steps)
    assert "python -m pytest" in commands
    assert "python -m pgp run-sim --smoke" in commands
    assert "python -m pgp validate runs/sim-smoke/episodes.jsonl" in commands
    assert "pip install -e \".[dev]\"" in commands
    matrix = job["strategy"]["matrix"]["python-version"]
    assert len(matrix) == 2
    assert all(version.startswith("3.") for version in matrix)
    assert "pull_request" in text


def test_no_obvious_secrets_in_repository(repo_root):
    skip_dirs = {".git", ".venv", "runs", "__pycache__", ".pytest_cache", "build", "dist"}
    offenders: list[str] = []
    for path in repo_root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in skip_dirs for part in path.relative_to(repo_root).parts):
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for pattern in SECRET_PATTERNS:
            if pattern.search(content):
                offenders.append(f"{path.relative_to(repo_root)}: {pattern.pattern}")
    assert offenders == []
