# Shortcuts for working on wiki-places. `make` (or `make help`) lists them.
# Python 3.11+, standard library only; ruff and pre-commit run through uvx when they
# are not installed.

PYTHON     ?= python3 -I
RUFF       ?= $(shell command -v ruff >/dev/null 2>&1 && echo ruff || echo uvx ruff)
PRE_COMMIT ?= $(shell command -v pre-commit >/dev/null 2>&1 && echo pre-commit || echo uvx pre-commit)
OUT        ?= out
CC         ?= bd

.DEFAULT_GOAL := help
.PHONY: help setup test lint format check build build-all countries clean

help: ## List the shortcuts
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*## "}; {printf "  make %-10s %s\n", $$1, $$2}'

setup: ## Turn on the pre-commit hooks (once per clone)
	$(PRE_COMMIT) install

test: ## Unit tests, no network
	$(PYTHON) -m unittest discover -s tests

lint: ## Ruff: lint and format check (88 columns), no changes
	$(RUFF) check .
	$(RUFF) format --check .

format: ## Ruff: fix what it can and format
	$(RUFF) check --fix .
	$(RUFF) format .

check: ## Every pre-commit hook on every file
	$(PRE_COMMIT) run --all-files

build: _contact ## Build one or more countries into out/: make build CC="bd np"
	$(PYTHON) scripts/build_places.py $(CC) --out $(OUT)

build-all: _contact ## Build every country (a day or more; run again to carry on)
	$(PYTHON) scripts/build_places.py all --out $(OUT) --skip-days 20

countries: _contact ## Regenerate countries/generated.json from Wikidata
	$(PYTHON) scripts/make_countries.py

clean: ## Remove build output and caches
	rm -rf $(OUT) .ruff_cache
	find . -name __pycache__ -type d -prune -exec rm -rf {} +

# Wikimedia asks every bot for a contact (sent in the User-Agent)
_contact:
	@test -n "$$WIKI_PLACES_CONTACT" || { \
		echo "Set WIKI_PLACES_CONTACT to a URL or e-mail where Wikimedia can reach you:"; \
		echo "  export WIKI_PLACES_CONTACT=you@example.com"; exit 1; }
