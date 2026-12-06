# Every target with a "## comment" shows up in `make help`.
.DEFAULT_GOAL := help
SHELL         := bash
UV            ?= uv
RUN           := $(UV) run
CONFIG        ?= configs/default.yaml

.PHONY: help
help: ## List targets
	@grep -hE '^[a-zA-Z0-9_-]+:.*?## ' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

# ── setup ─────────────────────────────────────────────────────────────────────

.PHONY: setup
setup: install ## Create the env (uv sync --all-groups), install hooks, print resolved paths
	$(RUN) python -m h2a_exposure.config

.PHONY: install
install: ## Create .venv with all dependency groups and install git hooks
	$(UV) sync --all-groups
	@if [ -d .git ]; then $(RUN) pre-commit install; else echo "No .git yet: run 'git init' then 'make hooks'."; fi

.PHONY: hooks
hooks: ## Install the pre-commit git hooks
	$(RUN) pre-commit install

.PHONY: lock
lock: ## Refresh uv.lock after editing dependencies
	$(UV) lock

.PHONY: env
env: ## Copy .env.example to .env (never overwrites)
	@if [ -f .env ]; then echo ".env exists, leaving it alone."; else cp .env.example .env && echo "Created .env; fill in the values."; fi

# ── data (Sprint 0) ───────────────────────────────────────────────────────────
# Windows without make: run the command after `$(RUN)` directly, e.g.
#   uv run python -m h2a_exposure.data.stage_raw

.PHONY: stage-data
stage-data: ## S0-2 register/copy raw files, write data/MANIFEST.csv, lock data/raw (SOURCE=dir to copy from)
	$(RUN) python -m h2a_exposure.data.stage_raw $(if $(SOURCE),--source "$(SOURCE)",)

.PHONY: verify-data
verify-data: ## S0-2 re-hash data/raw against the manifest + check required inputs
	$(RUN) python -m h2a_exposure.data.verify

.PHONY: catalog
catalog: ## S0-3 file catalog (reports/discovery/file_catalog.csv)
	$(RUN) python -m h2a_exposure.discovery.catalog

.PHONY: profile-h2a
profile-h2a: ## S0-4 H-2A schema presence, Michigan profile, anchors
	$(RUN) python -m h2a_exposure.discovery.h2a_profile

.PHONY: anchors
anchors: ## S0-4 anchors only (expected / observed / pass)
	$(RUN) python -m h2a_exposure.discovery.anchors

.PHONY: profile-fsa
profile-fsa: ## S0-5 FSA snapshot proof + Michigan profile + crop-group map proposal
	$(RUN) python -m h2a_exposure.discovery.fsa_profile

.PHONY: profile-nass
profile-nass: ## S0-6 NASS feature candidates
	$(RUN) python -m h2a_exposure.discovery.nass_profile

.PHONY: feasibility
feasibility: ## S0-8 panel-window, worker-hours and job-title evidence
	$(RUN) python -m h2a_exposure.discovery.feasibility

.PHONY: harmonize
.PHONY: discovery
discovery: catalog profile-h2a anchors profile-fsa profile-nass feasibility ## All Sprint 0 discovery reports

# ── template example stages (scaffold demo; replaced from Sprint 1) ───────────

harmonize: ## Sprint 1 H-2A case table, geocoding, county-year table, housing
	uv run python -m h2a_exposure.harmonize.h2a
	uv run python -m h2a_exposure.geo.geocode
	uv run python -m h2a_exposure.harmonize.county_year
	uv run python -m h2a_exposure.harmonize.housing

.PHONY: validate
validate: ## Validate the run config and print its hash (CONFIG=...)
	$(RUN) kdd-michigan-h2a-farming validate --config $(CONFIG)

.PHONY: sample
sample: ## Write synthetic demo inputs into data/interim/samples (template stages)
	$(RUN) kdd-michigan-h2a-farming sample --config $(CONFIG)

.PHONY: run
run: ## Run the pipeline (CONFIG=...)
	$(RUN) kdd-michigan-h2a-farming run --config $(CONFIG)

.PHONY: notebook
notebook: ## Start JupyterLab in notebooks/
	$(RUN) jupyter lab --notebook-dir=notebooks

# ── quality ───────────────────────────────────────────────────────────────────

.PHONY: lint
lint: ## Lint with ruff
	$(RUN) ruff check .

.PHONY: lint-fix
lint-fix: ## Lint and apply safe fixes
	$(RUN) ruff check . --fix

.PHONY: fmt
fmt: ## Format with ruff
	$(RUN) ruff format .

.PHONY: fmt-check
fmt-check: ## Check formatting without writing (CI)
	$(RUN) ruff format --check .

.PHONY: typecheck
typecheck: ## Type-check src/ with mypy
	$(RUN) mypy

.PHONY: check
check: lint fmt-check typecheck ## lint + fmt-check + typecheck (no writes)

.PHONY: precommit
precommit: ## Run every pre-commit hook on all files
	$(RUN) pre-commit run --all-files

# ── tests ─────────────────────────────────────────────────────────────────────

.PHONY: test
test: ## Full test suite (integration tests skip when their service is down)
	$(RUN) pytest

.PHONY: test-unit
test-unit: ## Unit tests only: no network, no services
	$(RUN) pytest tests/unit

.PHONY: test-integration
test-integration: ## Integration tests only
	$(RUN) pytest tests/integration

.PHONY: test-cov
test-cov: ## Tests with coverage (fails under the threshold in pyproject.toml)
	$(RUN) pytest --cov --cov-report=term-missing

.PHONY: test-k
test-k: ## Tests matching a keyword: make test-k K=split
	$(RUN) pytest -k "$(K)"

# ── housekeeping ──────────────────────────────────────────────────────────────

.PHONY: clean
clean: ## Remove caches and build output (keeps data/, models/, .venv)
	$(RUN) python -c "import shutil, pathlib; [shutil.rmtree(p, ignore_errors=True) for p in ['.pytest_cache', '.ruff_cache', '.mypy_cache', 'htmlcov', 'build', 'dist']]; [shutil.rmtree(p) for p in pathlib.Path('.').rglob('__pycache__') if '.venv' not in p.parts]; pathlib.Path('.coverage').unlink(missing_ok=True)"
