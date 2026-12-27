# The Robot Proving Ground — PGP-0 Reliability Harness (v0.1 draft)

**The one question v0 answers:**
*When the world moves — camera shifted, lights dimmed, clutter added, object swapped, instruction reworded, someone reaches in — which open robot arms + open AI policies keep working, and how do they fail?*

The Robot Proving Ground is an open reliability benchmark for tabletop robot arms and open AI policies: one protocol (**PGP-0**), one open **Reliability Harness**, one public Report Card and an open failure databank. We publish reliability evidence; we do not issue pass/fail verdicts.

> **Status: PGP-0 v0.1 is a draft; tasks/parameters freeze at day 14; nothing here is a benchmark result yet.**

## v0 scope

- **PGP-0 protocol (draft v0.1)** — [docs/pgp-0/protocol-draft-v0.1.md](docs/pgp-0/protocol-draft-v0.1.md): 10 provisional tabletop manipulation tasks × 6 named perturbations (nominal + P1–P6), 90 s time budget, 4–5 open policies, binary success criteria, reliability retention (perturbed ÷ nominal), Wilson 95% intervals, and a fixed 8-label failure taxonomy.
- **Test matrix (planned):** SO-101 primary arm + a second arm (second SO-101 preferred; Reachy Mini Lite only if it arrives inside the pilot) × ACT, SmolVLA, π0.5, GR00T N1.x; ≥5 trials/cell on hardware and ≥20 trials/cell in sim; sim and hardware reported separately, never merged.
- **Open Reliability Harness** — this repo: draft protocol configs, flight-recorder JSON Schemas (episode + per-timestep stream), a record builder and validator CLI, deterministic seed derivation, Wilson/retention helpers, the `Policy` interface (`reset`/`act`), reset/perturbation descriptors P1–P6, and a deterministic pipeline smoke placeholder.
- **Docs** — the Researcher's [30-day bench pilot plan](docs/bench/30-day-bench-plan.md) and the day-14 [open items / freeze checklist](docs/pgp-0/open-items.md).

## Explicit non-goals (v0)

- No safety certification, no regulatory evidence packs, no Machinery Regulation / AI Act conformity claims — we are not a notified body; safety is the *why*, not v0's product.
- No partner labs / partner-lab network, no annual report, no 25-builder cohort (year-2 only, and only if Report Card #1 earns it).
- No new simulators, no policy research, no hardware design, no cobots/humanoids.
- The word is **reliability**, not safety: publish evidence, never pass/fail verdicts.

## Status

**PGP-0 v0.1 is a draft; tasks/parameters freeze at day 14; nothing here is a benchmark result yet.** Configs under `configs/pgp-0/` are marked `status: draft` and may change before the freeze; the checklist is [docs/pgp-0/open-items.md](docs/pgp-0/open-items.md). This repository currently contains the day 1–7 foundations: harness scaffold, protocol configs, flight-recorder schema and a pipeline smoke placeholder. It does not contain MuJoCo physics, trained policies, hardware scripts or benchmark numbers.

## Repository layout

```
.
├── LICENSE                  Apache-2.0 (code)
├── LICENSE-DATA             CC-BY-4.0 (data and docs)
├── README.md
├── Makefile
├── pyproject.toml
├── .github/workflows/ci.yml
├── configs/pgp-0/           draft protocol configs (status: draft until day-14 freeze)
│   ├── protocol.v0.1.yaml
│   ├── tasks.v0.1.yaml              T1–T10, binary criteria, 90 s budget
│   ├── perturbations.v0.1.yaml      P1–P6, sim draft values + hardware draft setup
│   └── failure-taxonomy.v0.1.yaml   8 fixed failure labels
├── docs/
│   ├── pgp-0/protocol-draft-v0.1.md verbatim Researcher protocol draft + provenance
│   ├── pgp-0/open-items.md          day-14 freeze checklist (protocol §9)
│   └── bench/30-day-bench-plan.md   bench pilot plan + provenance
├── schema/
│   ├── pgp-0-episode.schema.json    JSON Schema 2020-12, one record per episode
│   └── pgp-0-stream.schema.json     JSON Schema 2020-12, per-timestep stream record
├── src/pgp/
│   ├── config.py                    config loader + cross-checks
│   ├── seeding.py                   deterministic seed derivation from trial coordinates
│   ├── records.py                   episode/stream record builder + JSONL writer
│   ├── validate.py                  schema validator module
│   ├── metrics.py                   Wilson 95% interval, retention, bootstrap retention CI
│   ├── policy.py                    Policy interface (reset/act) + Observation/ResetContext
│   ├── conditions.py                reset + perturbation descriptors for P1–P6
│   ├── backends/placeholder.py      deterministic pipeline smoke placeholder (not physics)
│   ├── adapters/lerobot_adapter.py  documented LeRobot adapter seam (stub, no integration)
│   ├── sim_smoke.py                 sim smoke runner + summary
│   └── cli.py                       `python -m pgp` CLI
└── tests/                           pytest suite
```

## Install the dev environment

Python 3.11+ is required (CI runs 3.12 and 3.13). Core and dev dependencies are pinned in `pyproject.toml`; the harness itself uses the standard library plus PyYAML and jsonschema.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

## Run the tests

```sh
python -m pytest
# or
make test
```

## Run the one-command sim smoke test

```sh
python -m pgp run-sim --smoke
# or
make sim-smoke
```

This runs the placeholder pipeline for the 10 task ids × 7 conditions (nominal + P1–P6; 1 trial per cell by default), writes gitignored output under `runs/sim-smoke/` (`episodes.jsonl`, `streams/<episode_id>.jsonl`, `summary.json`), validates every record against the JSON Schemas, prints a short summary, and exits nonzero if any record is invalid.

Validate any JSONL file directly:

```sh
python -m pgp validate runs/sim-smoke/episodes.jsonl
python -m pgp validate runs/sim-smoke/streams/<episode_id>.jsonl --kind stream
```

> **Sim smoke placeholder warning:** `run-sim --smoke` uses a deterministic, stdlib-only placeholder backend (`src/pgp/backends/placeholder.py`). It is a **pipeline smoke placeholder** that exercises seeds → conditions → rollouts → labels → JSONL records → schema validation → summary. It is **NOT MuJoCo physics**, it runs no real policy, and its output is **NOT benchmark data** — outcomes are synthesized deterministically from the trial seed for pipeline testing only.

The MuJoCo backend and the LeRobot adapter are deliberately not implemented in this scaffold. `pyproject.toml` declares optional `[mujoco]` and `[lerobot]` extras for later workstreams; neither is installed in CI. `src/pgp/adapters/lerobot_adapter.py` documents the reset/act mapping as a seam and raises `NotImplementedError` on purpose — there is no fake integration.

## Licences

- **Code** — harness source (`src/`, `tests/`), JSON Schemas (`schema/`), `Makefile`, `pyproject.toml` and CI workflow: **Apache-2.0**, see [LICENSE](LICENSE).
- **Data and documentation** — `docs/`, `configs/`, this README, and any future datasets, rollout logs and videos: **CC-BY-4.0**, see [LICENSE-DATA](LICENSE-DATA).

## Protocol and plan

- Protocol draft: [docs/pgp-0/protocol-draft-v0.1.md](docs/pgp-0/protocol-draft-v0.1.md) (verbatim Researcher draft, status draft; freeze target day 14).
- Open items: [docs/pgp-0/open-items.md](docs/pgp-0/open-items.md).
- 30-day bench pilot plan: [docs/bench/30-day-bench-plan.md](docs/bench/30-day-bench-plan.md).
