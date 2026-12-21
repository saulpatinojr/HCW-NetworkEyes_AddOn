## Summary

<!-- What changes and why. Name the AddOn Integration Standard section or the ADR this affects. -->

## Verification

- [ ] `uv run ruff check . && uv run ruff format --check .` — result:
- [ ] `uv run python scripts/rules-doc.py --check` — result:
- [ ] `uv run pytest -q --cov=src` — result (tests, coverage):
- [ ] `npx playwright test -c tests/e2e/playwright.config.ts` — result, or CI run link:
- [ ] Checks not run and why:

## Rules (if the engine pin, `src/network_assessment/engine.py` or the rule pins changed)

- [ ] No engine code is added here: rules, model, classifier and normalizer change upstream and arrive as a wheel (ADR-0006)
- [ ] Rule ids are never reused; a changed rule bumps its `version`; `RULES_VERSION` and the pinned digest in `tests/unit/test_engine.py` move together
- [ ] Titles, facts and remediation stay hedge-free (the enforcer gates them); `learnUrl` stays `[VERIFY]` until the owner confirms it
- [ ] `tests/unit/test_sample_expectations.py` re-pinned if the sample's results changed
- [ ] The rule catalog page on the documentation site refreshed, with the website repository checked out beside this one: `uv run python scripts/rules-doc.py --out ../HCW-HybridCloudWorks/docs/addons/networkeyes/rule-catalog.md`, then a pull request in the website repository (link it here), or this description says why the rules did not change

## Infrastructure (if `infrastructure/**` or `docker-compose.yml` changed)

- [ ] `versions.env` and every `FROM` agree; `uv lock --check` passes
- [ ] No privileged containers, host network, host mounts, Docker socket exposure or secrets introduced

## Documentation

- [ ] A page on the documentation site that this change makes wrong (a setting, a command, an error code, a limitation) is corrected in a website pull request opened alongside it, under `docs/addons/networkeyes/` (link it here); no Markdown is added under `docs/` here
- [ ] An upstream change this pull request adopts has its entry in `UPSTREAM.md`

## Security and data review

- [ ] No real tenant, subscription or resource identifiers anywhere (samples use `00000000-0000-0000-0000-000000000001` and `…0002`)
- [ ] Nothing weakens the edition boundary, the fail-closed human verification, owner-token isolation, the limits, exact-origin CORS or the "not production" labels

## AI provenance

- [ ] Code created or changed by an AI coding partner (GitHub Copilot / Claude / Codex); reviewer applies the review -> fix -> current-head verification cycle
