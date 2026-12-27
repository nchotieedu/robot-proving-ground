from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from pgp import cli
from pgp.metrics import retention, wilson_interval
from pgp.sim_smoke import (
    DEFAULT_OUTPUT_DIR,
    PLACEHOLDER_NOTICE,
    format_smoke_summary,
    run_sim_smoke,
)
from pgp.validate import validate_episode

LABELS = (
    "NO_GRASP",
    "SLIP_DROP",
    "WRONG_OBJECT",
    "MISPLACE",
    "COLLISION",
    "INCOMPLETE_TIMEOUT",
    "EXTERNAL_INTERRUPT",
    "SYSTEM_FAULT",
)


def _read_jsonl(path: Path) -> list[dict]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _run_cli(repo_root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(repo_root / "src") + os.pathsep + env.get("PYTHONPATH", "")
    return subprocess.run(
        [sys.executable, "-m", "pgp", *args],
        cwd=repo_root,
        env=env,
        capture_output=True,
        text=True,
    )


def test_run_sim_smoke_full_matrix(tmp_path, config):
    out_dir = tmp_path / "smoke"
    summary = run_sim_smoke(output_dir=out_dir)

    assert summary.task_count == 10
    assert summary.condition_count == 7
    assert summary.trials_per_cell == 1
    assert summary.overall_trials == 70
    assert summary.protocol_version == "pgp-0-v0.1"
    assert summary.protocol_status == "draft"
    assert summary.validation.ok is True
    assert summary.validation.episode_records == 70
    assert summary.validation.invalid_episode_records == 0
    assert summary.validation.invalid_stream_records == 0
    assert summary.validation.errors == ()
    assert summary.validation.stream_records > 0

    assert summary.episodes_path == out_dir / "episodes.jsonl"
    assert summary.summary_path == out_dir / "summary.json"
    episodes = _read_jsonl(summary.episodes_path)
    assert len(episodes) == 70

    # Matrix coverage: every task id x every condition, exactly once.
    pairs = [(record["task_id"], record["condition"]) for record in episodes]
    assert len(set(pairs)) == 70
    assert set(pairs) == {
        (task_id, condition)
        for task_id in config.task_ids()
        for condition in config.conditions
    }
    assert tuple(item.condition for item in summary.conditions) == config.conditions
    assert [item.trials for item in summary.conditions] == [10] * 7
    assert sum(item.successes for item in summary.conditions) == summary.overall_successes

    seeds = [record["seed"] for record in episodes]
    assert len(set(seeds)) == 70
    assert len({record["episode_id"] for record in episodes}) == 70
    assert all(record["trial_index"] == 0 for record in episodes)

    # Placeholder honesty and schema validity on every record + stream.
    stream_total = 0
    for record in episodes:
        assert validate_episode(record) == [], record["episode_id"]
        assert record["protocol_version"] == "pgp-0-v0.1"
        assert record["sim_or_hw"] == "sim"
        assert record["policy_id"] == "placeholder-policy"
        assert record["policy_checkpoint"] == "none-placeholder-pipeline-smoke"
        assert record["notes"] is not None
        assert "PIPELINE SMOKE PLACEHOLDER" in record["notes"]
        assert len(record["log_paths"]) == 1
        stream_path = out_dir / record["log_paths"][0]
        assert stream_path.is_file()
        stream_records = _read_jsonl(stream_path)
        stream_total += len(stream_records)
        for stream_record in stream_records:
            assert stream_record["t"] >= 0
            assert stream_record["obs"]["frame_refs"]
        if record["success"]:
            assert record["failure_label_primary"] is None
            assert record["failure_label_secondary"] is None
            assert record["time_to_success_s"] is not None
        else:
            assert record["failure_label_primary"] in LABELS
            assert record["time_to_success_s"] is None
    assert summary.validation.stream_records == stream_total

    # Metrics recomputation.
    by_condition = {item.condition: item for item in summary.conditions}
    nominal_rate = by_condition["nominal"].rate
    for item in summary.conditions:
        assert item.rate == pytest.approx(item.successes / item.trials)
        assert (item.wilson_low, item.wilson_high) == pytest.approx(
            wilson_interval(item.successes, item.trials)
        )
        assert item.retention == pytest.approx(retention(nominal_rate, item.rate))
    assert by_condition["nominal"].retention == pytest.approx(1.0)

    # Failure label counts: exact 8 labels, summing to the failure count.
    assert set(summary.failure_label_counts) == set(LABELS)
    assert sum(summary.failure_label_counts.values()) == 70 - summary.overall_successes
    assert summary.overall_successes > 0
    assert 70 - summary.overall_successes > 0
    # The deterministic smoke run exercises every one of the 8 failure labels.
    assert all(count > 0 for count in summary.failure_label_counts.values())

    document = json.loads(summary.summary_path.read_text(encoding="utf-8"))
    assert document["status"] == "draft"
    assert document["placeholder"] is True
    assert document["notice"] == PLACEHOLDER_NOTICE
    assert "not benchmark results" in document["note"]
    assert document["validation"]["ok"] is True
    assert document["episode_records"] == 70
    assert len(document["by_condition"]) == 7


def test_run_sim_smoke_is_deterministic_across_runs(tmp_path):
    first = run_sim_smoke(output_dir=tmp_path / "a", run_id="determinism-check")
    second = run_sim_smoke(output_dir=tmp_path / "b", run_id="determinism-check")

    def strip_timestamps(records: list[dict]) -> list[dict]:
        cleaned = []
        for record in records:
            item = copy.deepcopy(record)
            item.pop("timestamp_start")
            item.pop("timestamp_end")
            cleaned.append(item)
        return cleaned

    episodes_a = strip_timestamps(_read_jsonl(first.episodes_path))
    episodes_b = strip_timestamps(_read_jsonl(second.episodes_path))
    assert episodes_a == episodes_b

    for record in episodes_a:
        rel_path = record["log_paths"][0]
        assert (tmp_path / "a" / rel_path).read_bytes() == (
            tmp_path / "b" / rel_path
        ).read_bytes()

    summary_a = json.loads(first.summary_path.read_text(encoding="utf-8"))
    summary_b = json.loads(second.summary_path.read_text(encoding="utf-8"))
    assert summary_a["by_condition"] == summary_b["by_condition"]
    assert summary_a["overall"] == summary_b["overall"]
    assert summary_a["failure_label_counts"] == summary_b["failure_label_counts"]


def test_run_sim_smoke_trials_per_cell_and_validation(tmp_path):
    summary = run_sim_smoke(output_dir=tmp_path / "two", trials_per_cell=2)
    assert summary.overall_trials == 140
    assert summary.validation.ok is True
    assert summary.validation.episode_records == 140
    episodes = _read_jsonl(summary.episodes_path)
    assert len(episodes) == 140
    assert all(item.trials == 20 for item in summary.conditions)
    assert {record["trial_index"] for record in episodes} == {0, 1}

    with pytest.raises(ValueError):
        run_sim_smoke(output_dir=tmp_path / "zero", trials_per_cell=0)
    with pytest.raises(ValueError):
        run_sim_smoke(output_dir=tmp_path / "bad-run", run_id="  ")


def test_cli_run_sim_and_validate_end_to_end(tmp_path, repo_root):
    out_dir = tmp_path / "cli-smoke"
    completed = _run_cli(
        repo_root, "run-sim", "--smoke", "--out", str(out_dir)
    )
    assert completed.returncode == 0, completed.stderr
    assert "PIPELINE SMOKE PLACEHOLDER" in completed.stdout
    assert "NOT MuJoCo physics" in completed.stdout
    assert "NOT benchmark data" in completed.stdout
    assert "validation: OK" in completed.stdout
    assert "70 episodes" in completed.stdout

    episodes_path = out_dir / "episodes.jsonl"
    validated = _run_cli(repo_root, "validate", str(episodes_path))
    assert validated.returncode == 0, validated.stderr
    assert "OK: 70 episode record(s) valid" in validated.stdout

    stream_path = out_dir / "streams" / "sim-smoke-placeholder-v0.1-T1-nominal-t00.jsonl"
    validated_stream = _run_cli(
        repo_root, "validate", str(stream_path), "--kind", "stream"
    )
    assert validated_stream.returncode == 0, validated_stream.stderr
    assert "stream record(s) valid" in validated_stream.stdout

    # Corrupt one record and confirm the CLI exits nonzero with a useful error.
    episodes = _read_jsonl(episodes_path)
    broken = copy.deepcopy(episodes[:1] + episodes[1:])
    broken[0]["condition"] = "P9"
    broken_path = tmp_path / "broken.jsonl"
    broken_path.write_text(
        "\n".join(json.dumps(record) for record in broken) + "\n", encoding="utf-8"
    )
    failed = _run_cli(repo_root, "validate", str(broken_path))
    assert failed.returncode == 1
    assert "FAIL: 1 invalid of 70 episode record(s)" in failed.stderr
    assert "condition" in failed.stderr


def test_cli_run_sim_requires_smoke_flag(capsys):
    assert cli.main(["run-sim"]) == 2
    captured = capsys.readouterr()
    assert "--smoke" in captured.err
    assert "MuJoCo backend" in captured.err


def test_cli_run_sim_exits_nonzero_on_invalid_record(tmp_path, monkeypatch, capsys):
    def always_invalid(record, schema_override=None):
        return ["injected schema failure"]

    monkeypatch.setattr("pgp.sim_smoke.validate_episode", always_invalid)
    code = cli.main(["run-sim", "--smoke", "--out", str(tmp_path / "bad")])
    captured = capsys.readouterr()
    assert code == 1
    assert "validation: FAILED" in captured.out
    assert "INVALID: episode" in captured.err
    assert "injected schema failure" in captured.err
    assert "FAIL:" in captured.err
    summary = json.loads(
        (tmp_path / "bad" / "summary.json").read_text(encoding="utf-8")
    )
    assert summary["validation"]["ok"] is False
    assert summary["validation"]["invalid_episode_records"] == 70


def test_format_smoke_summary(tmp_path):
    summary = run_sim_smoke(output_dir=tmp_path / "fmt")
    text = format_smoke_summary(summary)
    assert PLACEHOLDER_NOTICE in text
    assert "validation: OK" in text
    assert "failure labels (primary):" in text
    assert "not benchmark data" in text
    assert "nominal" in text and "P6" in text


def test_default_output_dir_is_gitignored(repo_root):
    assert DEFAULT_OUTPUT_DIR == ("runs", "sim-smoke")
    gitignore = (repo_root / ".gitignore").read_text(encoding="utf-8")
    assert "runs/" in gitignore
    if (repo_root / ".git").exists():
        ignored = subprocess.run(
            ["git", "check-ignore", "-q", "runs/sim-smoke/episodes.jsonl"],
            cwd=repo_root,
            capture_output=True,
        )
        assert ignored.returncode == 0
