.DEFAULT_GOAL := help
.PHONY: help setup demo test test-python test-terraform test-chart eval drill serve clean

PYTHON  ?= python3
BIN     := $(CURDIR)/.venv/bin
COPILOT := projects/incident-copilot
COST    := projects/cost-guard
AZURE   := projects/azure-ai-platform
CHART   := $(COPILOT)/deploy/helm/incident-copilot
SUITES  := $(wildcard $(AZURE)/modules/*/tests) $(AZURE)/stacks/ai-platform/tests

help: ## Show this list
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F ':.*## ' '{printf "  make %-16s %s\n", $$1, $$2}'

setup: ## Install both Python projects into .venv
	@$(PYTHON) -c 'import sys; sys.exit(sys.version_info < (3, 12))' || \
	  { echo "This needs Python 3.12 or newer. If you have it under another name: make setup PYTHON=python3.13"; exit 1; }
	$(PYTHON) -m venv .venv
	$(BIN)/pip install --quiet --editable "$(COPILOT)[dev]" --editable "$(COST)[dev]"
	@echo "Ready. Next: make demo"

demo: ## Triage a sample alert and write a sample cost report
	@cd $(COPILOT) && $(BIN)/copilot triage examples/alertmanager-oom.json
	@printf '\n----------------------------------------\n\n'
	@$(BIN)/cost-guard sample sample-bill.csv
	@$(BIN)/cost-guard report sample-bill.csv --policy $(COST)/policy.yaml --html cost-report.html
	@printf '\nOpen cost-report.html in a browser to see the full report.\n'

serve: ## Run the triage service at http://127.0.0.1:8080/docs
	cd $(COPILOT) && COPILOT_ALLOW_ANONYMOUS=true $(BIN)/copilot serve

test: test-python test-terraform test-chart ## Run every check that CI runs, except the cluster test

test-python: ## Lint, type-check and test both Python projects
	@for project in $(COPILOT) $(COST); do \
	  echo "== $$project"; \
	  (cd $$project && $(BIN)/ruff check . && $(BIN)/ruff format --check . && $(BIN)/mypy && $(BIN)/pytest) || exit 1; \
	done

test-terraform: ## Test the Azure platform against a simulated Azure (needs terraform)
	terraform fmt -check -recursive $(AZURE)
	@for suite in $(SUITES); do \
	  echo "== $${suite%/tests}"; \
	  (cd $${suite%/tests} && terraform init -backend=false -input=false >/dev/null && terraform test) || exit 1; \
	done

test-chart: ## Check the Helm chart and alert rules (needs helm and promtool)
	helm lint --strict $(CHART)
	cd $(CHART)/alerts && promtool test rules rules_test.yaml

eval: ## Measure runbook search and cost detection
	@cd $(COPILOT) && $(BIN)/copilot eval
	@echo
	@$(BIN)/cost-guard evaluate

drill: ## Break the AI model on purpose and measure what happens (about 2 minutes)
	cd $(COPILOT) && $(BIN)/python drills/failure_drill.py

clean: ## Delete everything the other commands created
	rm -rf .venv sample-bill.csv cost-report.html
	find projects -type d \( -name .terraform -o -name __pycache__ -o -name '*.egg-info' \) -prune -exec rm -rf {} +
