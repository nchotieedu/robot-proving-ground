PYTHON ?= python3

.PHONY: install test sim-smoke validate

install:
	$(PYTHON) -m pip install -e ".[dev]"

test:
	$(PYTHON) -m pytest

sim-smoke:
	$(PYTHON) -m pgp run-sim --smoke

validate:
	$(PYTHON) -m pgp validate runs/sim-smoke/episodes.jsonl
