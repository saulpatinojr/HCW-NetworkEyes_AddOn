# Network Assessment lab edition. Every target is a plain uv invocation; nothing reaches a cloud.
.PHONY: setup lint test run image e2e rules-doc package clean

# .python-version names the line only (3.15). uv refuses to pin that line against requires-python >=3.15.2, because
# the line also covers 3.15.0 and 3.15.1, so the pin skips that check (--no-project). uv sync then uses the 3.15
# interpreter it finds, and fails if that one is older than 3.15.2 (`uv python install 3.15.2` fixes that).
setup:
	uv python pin --no-project 3.15
	uv sync

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run python scripts/rules-doc.py --check
	uv run python scripts/check_release_version.py

test:
	uv run pytest -q --cov=src --cov-report=term-missing

run:
	NA_ALLOW_NO_TURNSTILE=1 PORT=8080 uv run python -m network_assessment

image:
	docker build -f infrastructure/docker/Dockerfile --build-arg EDITION=lab -t img-ne-lab-addon:dev .

e2e:
	npx --yes playwright@1.63.0 test -c tests/e2e/playwright.config.ts

# The rule catalog is a page on the documentation site, written in the website repository. With that repository
# checked out beside this one, this refreshes the page there; open a pull request in the website repository with it.
rules-doc:
	uv run python scripts/rules-doc.py --out ../HCW-HybridCloudWorks/docs/addons/networkeyes/rule-catalog.md

package:
	bash scripts/package-repository.sh

clean:
	rm -rf .venv .pytest_cache .ruff_cache .coverage htmlcov hcw-networkeyes-addon.zip test-results playwright-report
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
