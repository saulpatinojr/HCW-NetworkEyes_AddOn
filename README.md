<p align="center">
  <img src=".github/assets/banner.svg" alt="NetworkEyes lab edition banner in the app's own aqua: the Hybrid Cloud Works logo and name, a 'Lab edition' pill, the product name and the words 'Assess an Azure network export in your browser. No cloud connectivity by design. Uploads expire after two hours', beside a hub with an eye in it and six spokes. It has a light and a dark version." width="100%">
</p>

# Hybrid Cloud Works Network Assessment (lab edition)

[![ci](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/actions/workflows/ci.yml/badge.svg)](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/actions/workflows/ci.yml)
[![security](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/actions/workflows/security.yml/badge.svg)](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/actions/workflows/security.yml)
[![publish-images](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/actions/workflows/publish-images.yml/badge.svg)](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/actions/workflows/publish-images.yml)
[![core-update](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/actions/workflows/core-update.yml/badge.svg)](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/actions/workflows/core-update.yml)
[![version](https://img.shields.io/badge/version-0.2.0-006569)](CHANGELOG.md)
[![engine](https://img.shields.io/badge/engine%20wheel-0.1.6-006569)](pyproject.toml)
[![python](https://img.shields.io/badge/python-3.15.2%2B-3776AB?logo=python&logoColor=white)](.python-version)
[![image](https://img.shields.io/badge/docker.io-hybridcloudworks%2Fimg--ne--lab--addon-2496ED?logo=docker&logoColor=white)](https://docs.hybridcloudworks.com/addons/networkeyes/lab-host-deployment/)
[![license](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

I review a lot of Azure network designs, and the same questions come up every time: what talks to what, and what is
open that should not be. The full NetworkEyes App discovers a live Azure or AWS network under a deployment's own identity. That is the right
tool for an engagement, and the wrong thing to ask a stranger to install just to see what it finds. So this lab
edition takes the other road: you export your network resources from Azure Resource Graph, upload the file, and the
same engine evaluates it in memory. **It never connects to a cloud, never asks for credentials and keeps nothing.**

Upload the JSON that `az graph query` prints for `microsoft.network/*`, or the CSV that Resource Graph Explorer
downloads, and you get back:

- the **topology pattern** the classifier sees (hub-spoke, vWAN, mesh or isolated);
- a **findings table**, where every finding carries the observed fact and the field it came from;
- the **rules the export cannot answer** (metrics, diagnostic settings, BGP state, cost), listed as `unknowns` in the
  data, not only in prose;
- a **report bundle** to download, which always includes `NOT-FOR-PRODUCTION.md`.

An upload is returned only to the browser session that holds its owner token, and it expires after two hours or when
you delete it.

> [!TIP]
> **Try it now** on the website at
> [hybridcloudworks.com/tools/network-assessment](https://hybridcloudworks.com/tools/network-assessment), or run it on
> your own machine with the [Quick start](#quick-start) below. There is no account and nothing to install in Azure:
> you export, you upload, you read.

![The Network Assessment pane after a run on the built-in sample: seven summary tiles (45 findings, of which 3 critical, 11 high, 19 medium, 10 low and 2 informational, and 11 rules the export cannot answer), a note that the topology is hub-spoke with two hubs and two spokes, and the start of the findings table with its rule, severity, resource, type, category and observed fact columns.](.github/assets/network-assessment-sample-result.png)

*What a run looks like.* The picture shows the built-in fictional sample ("Use the sample export" in the pane), not a
real estate: its subscriptions are `00000000-0000-0000-0000-000000000001` and `…0002`, and every resource is named
`hcw-sample-*`. What you get back is described on the documentation site in
[Output bundle](https://docs.hybridcloudworks.com/addons/networkeyes/output-bundle/) and
[User guide](https://docs.hybridcloudworks.com/addons/networkeyes/user-guide/) (the export commands, what the pane does,
and what an export cannot show).

> [!IMPORTANT]
> **Lab edition, not production.** Limitations are recorded in [`VALIDATION.md`](VALIDATION.md). Every rule's
> reference link and every compliance-framework reference is marked `[VERIFY]` until the owner confirms it
> ([`NOTICE`](NOTICE)).

## The limits

| Upload size | Rows per upload | Kept in memory | Lifetime | Uploads per client | Running at once |
|:---:|:---:|:---:|:---:|:---:|:---:|
| **5 MB** | **5,000** | **200** assessments | **120 minutes** | **10** per 10 minutes | **2** |

The first four are the API's published limits (`API_LIMITS` in `src/network_assessment/security/limits.py`); the rate limit
and the concurrency cap are settings in `src/network_assessment/config.py` (`NA_RATE_LIMIT_POSTS`, `NA_RATE_LIMIT_WINDOW_MINUTES`,
`NA_MAX_CONCURRENT`). Past the concurrency cap the API answers `503 overloaded` with `Retry-After: 2`.

## How an upload flows

```mermaid
flowchart LR
  You["You: az graph query<br/>or Resource Graph Explorer CSV"]
  Pane["Pane on hybridcloudworks.com<br/>human verification"]
  subgraph Lab["Lab edition (this repository), in memory only"]
    Parse["ingestion<br/>JSON or CSV, 5 MB, 5,000 rows"]
    Engine["engine wheel<br/>normalize, classify, evaluate"]
    Store["store<br/>owner token, expires after two hours"]
  end
  Out["Findings, unknowns,<br/>report bundle"]
  You --> Pane --> Parse --> Engine --> Store --> Out
```

## The engine it installs

The rules are not written here. The engine comes from the App
([HCW-NetworkEyes_App](https://github.com/saulpatinojr/HCW-NetworkEyes_App)) as the
`network-assessment-azure-engine` wheel, today version `0.1.6`, pinned by URL on the `# ENGINE_REF` line of
`pyproject.toml` and by sha256 in `uv.lock`. `src/network_assessment/engine.py` is the one place the lab reaches it, and
the lab refuses to start without it. Each new engine release arrives from `.github/workflows/core-update.yml` as a pull
request; what changed upstream, and what this edition did about it, is in [`UPSTREAM.md`](UPSTREAM.md). The interim copy
of the engine this repository carried until the wheel existed was deleted on 2026-11-08
([ADR-0006](https://docs.hybridcloudworks.com/addons/networkeyes/decisions/0006-the-engine-wheel-is-the-only-engine/),
which supersedes the interim part of
[ADR-0001](https://docs.hybridcloudworks.com/addons/networkeyes/decisions/0001-interim-ported-engine/)).

**Findings are hedge-free.** A finding states what the export carried, never what is assumed. The wheel's
observed-state enforcer checks every finding at evaluation time and withholds one whose wording hedges (its rule is then
listed in `unknowns` with the reason). This edition also checks every rule's title, description and remediation
against its own list of hedge words in CI (`engine.assert_text_is_hedge_free`, `tests/unit/test_engine.py`).

```mermaid
flowchart LR
  App["HCW-NetworkEyes_App<br/>engine, rules, appliance"]
  Wheel["network-assessment-azure-engine<br/>wheel on each engine-v* release"]
  Lab["HCW-NetworkEyes_AddOn<br/>lab edition (this repository)"]
  Image["docker.io/hybridcloudworks/img-ne-lab-addon<br/>scanned, by digest"]
  Site["hybridcloudworks.com<br/>/tools/network-assessment"]
  App -. "320-release-engine.yml" .-> Wheel
  Wheel -. "core-update PR pins it (ENGINE_REF)" .-> Lab
  Lab -- "publish-images.yml on vX.Y.Z tags" --> Image
  Image -- "lab host, digest pinned by the website" --> Site
```

## The boundary

| The lab edition can | The lab edition cannot |
|---|---|
| Read the file you upload, in memory | Reach any cloud: no cloud SDK is installed, and `publish-images.yml` proves `import azure` and `import msal` fail inside the built image |
| Return results to the session holding the owner token (hashed, compared in constant time; a foreign id answers `404`) | Start with a cloud identity: `src/network_assessment/edition.py` refuses to start when `IDENTITY_ENDPOINT`, `MSI_ENDPOINT`, `AZURE_CLIENT_SECRET`, `AZURE_FEDERATED_TOKEN_FILE`, `AZURE_CLIENT_ID` or `AZURE_TENANT_ID` is set |
| Answer only the exact website origins it is configured for (CORS) | Accept an upload without human verification, unless a local-only override is set (fail closed) |
| Write content-free logs | Keep anything after two hours, or reach the host's identity endpoint (bridge network, no host mounts) |

`tests/security/test_edition_boundary.py` fails the build if any of this could change.

## Connecting the website

| Concern | Where it is defined |
|---|---|
| The catalogue row (`id: network-assessment`), the `/tools/network-assessment` route, the status proxy projection, the pane protocol (`hcw-addon` messages, four states), the sandbox and the `downloads` capability request, the environment table, the copy rules | [`INTEGRATION.md`](INTEGRATION.md) |
| The one site route, pre-render and route-inventory entry | [Website routes](https://docs.hybridcloudworks.com/addons/networkeyes/website-routes/) (documentation site) |
| The API the pane calls (`/api/health`, `/api/config`, `/api/rules`, `/api/sample.*`, `/api/assessments`, bundle and file downloads, delete) | [`api/openapi.yaml`](api/openapi.yaml) |
| Hosting by the website's `addons` Ansible role: image by digest, env table, port 18082 on loopback, container hardening, the human-verification widget and vault key, Docker Hub publishing | [Lab host deployment](https://docs.hybridcloudworks.com/addons/networkeyes/lab-host-deployment/) (documentation site) |
| Threats and controls (in-memory data, owner tokens, limits, fail-closed verification, edition boundary, no path to the host's identity endpoint) | [Threat model](https://docs.hybridcloudworks.com/addons/networkeyes/threat-model/) (documentation site) |

Only public configuration crosses the boundary: the origin and the human-verification *site key* are public; the
verification *secret* lives in the lab host's vault, never in the site, Git or Terraform state.

## Quick start

Requires Python 3.15.2 or a later 3.15 release and [`uv`](https://docs.astral.sh/uv/) 0.13.7 or newer.

```bash
uv python pin --no-project 3.15 && uv sync
uv run pytest -q --cov=src                        # unit, contract, security, manifest; coverage gate 85
NA_ALLOW_NO_TURNSTILE=1 PORT=8080 uv run python -m network_assessment   # http://127.0.0.1:8080
curl -s http://127.0.0.1:8080/api/health
curl -s -X POST http://127.0.0.1:8080/api/assessments -H 'content-type: application/json' --data-binary @samples/sample-resource-graph.json
```

PowerShell:

```powershell
uv python pin --no-project 3.15; uv sync
uv run pytest -q --cov=src
$env:NA_ALLOW_NO_TURNSTILE = "1"; $env:PORT = "8080"; uv run python -m network_assessment
Invoke-RestMethod http://127.0.0.1:8080/api/health
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8080/api/assessments -ContentType application/json -InFile samples/sample-resource-graph.json
```

`NA_ALLOW_NO_TURNSTILE=1` is for local development and e2e only: without it and without `TURNSTILE_SECRET`, uploads
answer `503` (fail closed). Browser suite: `make e2e` (Playwright chromium). Container:
`docker compose up` (hardened, loopback-only). Export commands for a real estate: the [User guide](https://docs.hybridcloudworks.com/addons/networkeyes/user-guide/).

## Repository map

| Path | What |
|---|---|
| `src/network_assessment/engine.py` | The one import point of the engine wheel (rules, model, classifier, normalizer, observed-state enforcer); refuses to start without it |
| `src/network_assessment/ingestion` | `parse.py` (JSON array or `az graph query` envelope, Resource Graph Explorer CSV, portal CSV with the warning), `arg_row.py`; the wheel's normalizer maps the ~20 `microsoft.network/*` types onto its model |
| `src/network_assessment/report` | Summary document, `report.md`, the bundle |
| `src/network_assessment` | The lab application: `config.py` (`NA_*`), `edition.py` (import-time guard), `store.py`, `security/` (verification with hostname binding, headers, CORS, limits, rate limit, content-free logging), `routes/`, `app.py`, `assess.py`, `__main__.py` |
| `web/` | The pane: `index.html`, `app.js`, `styles.css`, `theme.css` and `places.js` (the design files every HCW app shares), the logo and the font |
| `samples/` | 48 fictional rows (subscriptions `…0001` hub and `…0002` spokes, `hcw-sample-*`, `eastus2`) in three export shapes, designed so every portable rule fires; results pinned in a test |
| `tests/` | `unit` (incl. ported rule tests, sample expectations, registry invariants), `contract` (the rules all four add-ons share; OpenAPI two-way), `security` (edition boundary, no secrets, content-free logs), `end_to_end` (manifest, provenance headers), `e2e` (Playwright, with a host page that applies the site's sandbox) |
| [`api/`](api/openapi.yaml) | `openapi.yaml`, the API the pane calls (`tests/contract` keeps it aligned with the implementation two-way) |
| [`INTEGRATION.md`](INTEGRATION.md) | How the website shows this AddOn; the website's guide-drift check reads its catalogue row |
| [`UPSTREAM.md`](UPSTREAM.md) | What changed in the App and what this edition did about it; read it before changing behaviour |
| [`infrastructure/`](infrastructure/README.md) | Dockerfile (two stages, hash-pinned, uid 10001, `HEALTHCHECK`), `versions.env`, `coder/template/main.tf` (`na-guided-lab` on `hcw-lab`) |
| `scripts/` | `rules-doc.py` (generates the rule catalog page for the documentation site, and checks it generates cleanly), `check-docs-governance.py` (no `docs/` folder, Markdown only in the allowed files, relative links resolve), `follow_website_base.py` (moves the base image pin; run by `base-update.yml`), `check_release_version.py` (the release guard: the version places, the tag and the changelog agree; run by `ci.yml`, `make lint` and `publish-images.yml`), `refuse-published-tag.sh` (asks Docker Hub whether a version's image tag already exists, so a published version is never built and pushed a second time; run by `publish-images.yml`), `verify-engine-provenance.sh` (checks GitHub's signed record of who built a new engine release; run by `core-update.yml`), `package-repository.{sh,ps1}` |

## Releases and artifacts

A `vX.Y.Z` tag builds the image, proves the edition boundary inside it, scans it (Trivy, HIGH/CRITICAL, fixed only), pushes
`docker.io/hybridcloudworks/img-ne-lab-addon:v<version>` with provenance and SBOM, attests it, and prints the
digest in the run summary. The website pins that digest in its lab-host `group_vars`; the digest is the only coupling.
Before anything is built, a release guard (`scripts/check_release_version.py`) refuses a tag that does not match the
version in the code or whose changelog section is missing, and a manual run of the workflow (the dry run) runs the same
checks first; the steps are in the runbook's [Releasing a version](https://docs.hybridcloudworks.com/addons/networkeyes/runbook/#releasing-a-version-the-dry-run-then-the-owners-tag) section.

**If a release stops half-way, or someone presses Re-run jobs.** A published version never changes: the website's lab
host uses the image by its digest (the fingerprint of the image), and every build applies Debian's security updates,
so a second build of the same commit is a different image. So before it builds anything, `publish-images.yml` asks
Docker Hub whether the image tag `vX.Y.Z` already exists, in a step named "This version is not already published"
(`scripts/refuse-published-tag.sh`). The image is pushed without a tag first and gets its `vX.Y.Z` tag last, after the
attestation (the signed record of where the image was built), so a run that stops earlier leaves no version tag.

If the answer is yes, the step is red and says "this version is already published; nothing was changed". If it cannot
get an answer (Docker Hub did not reply, or replied with an error), the step is also red and says "could not tell": it
never guesses. A run started by hand (**Run workflow**) is only allowed on `main`, and it never pushes. Only a tag of
the form `vX.Y.Z` starts the workflow.

The check protects versions released from the commit that added it onward. A re-run uses the workflow as it was when
the run first started, so the older release runs do not have it: do not press **Re-run jobs** on
[v0.1.5](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/actions/runs/47458551003) (until 4 January 2027),
[v0.1.6](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/actions/runs/49744764429) (until 15 January 2027),
[v0.2.0](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/actions/runs/52446206013) (until 28 January 2027).
GitHub allows a re-run for [30 days after a run started](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs),
so each button goes away by itself on the date shown.

| What happened | What a re-run does | What to do |
|---------------|--------------------|------------|
| The release finished, and someone pressed **Re-run jobs** | It stops at "This version is not already published". Nothing is rebuilt or moved. | Nothing. If a change is needed, release the next version. |
| The step says "could not tell" | Nothing was built or published. | Press **Re-run failed jobs**. An answer of "HTTP 429" (too many requests) often means the tag exists, so look at [`hybridcloudworks/img-ne-lab-addon` on Docker Hub](https://hub.docker.com/r/hybridcloudworks/img-ne-lab-addon/tags) first. |
| The run failed before the `vX.Y.Z` image tag was given (the build, a check, the scan, the push or the attestation) | It builds a new image and finishes. | If the cause was outside the repository (an outage), press **Re-run failed jobs**. If the cause is in the code or the workflow, a re-run cannot pick up a fix, because it runs the tagged commit: release the next patch version. Docker Hub may keep the first image as a digest that no tag points at; nothing uses it. |
| The run failed after the `vX.Y.Z` image tag was given | It stops: the version is published. | Nothing: the image is out and attested. Only the extra commit tag or the run's summary can be missing; the digest is on the [Tags page on Docker Hub](https://hub.docker.com/r/hybridcloudworks/img-ne-lab-addon/tags). |

"Release the next patch version" means the usual release steps with the last number of `X.Y.Z` raised by one. A tag is
never deleted or moved to get a second try.

<details>
<summary>Published versions and why each rebuild happened</summary>

Pushing needs the repository variables `DOCKERHUB_ENABLED` and `DOCKERHUB_CONNECTION` ([Lab host deployment](https://docs.hybridcloudworks.com/addons/networkeyes/lab-host-deployment/)); both are set, and `v0.1.0`, `v0.1.1-rc.1`, `v0.1.1` (published 2026-10-27) `v0.1.2` (published 2026-11-05) and `v0.1.3` (published 2026-11-09) were pushed that way. Release `0.1.4` is a rebuild with no change to the lab application, so that the image carries Debian's fixed glibc and clears CVE-2026-19499 and CVE-2026-5435, which Docker Scout found in `v0.1.3` ([website run 45092780931](https://github.com/saulpatinojr/HCW-HybridCloudWorks/actions/runs/45092780931)); it is published by the tag `v0.1.4`, which is the owner's call and is not made by the pull request that prepares it. Release `0.1.5` is another rebuild with no change to the lab application, so that the image carries Debian's fixed `libzstd1` and clears CVE-2026-124851, which the website's weekly image scan found in `v0.1.4` (website issue [2009](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/2009)); it is published by the tag `v0.1.5`, which is the owner's call and is not made by the pull request that prepares it. Release `0.1.6` is another rebuild with no change to the lab application, so that the image is built on `python:3.15.3-slim-trixie` and carries Debian's fixed `glibc` (`2.41-12+deb13u6`), clearing CVE-2026-136270 and CVE-2026-84243, which Docker Scout found in `v0.1.5` ([website run 49742442018](https://github.com/saulpatinojr/HCW-HybridCloudWorks/actions/runs/49742442018)); it is published by the tag `v0.1.6`, which is the owner's call and is not made by the pull request that prepares it. Release `0.2.0` gives the pane the look that the website and every HCW app share, fixes the start screen that overlapped itself, and moves the engine to `0.1.6` with no change to any result; it is published by the tag `v0.2.0`, which is the owner's call and is not made by the pull request that prepares it.

</details>

## What the export cannot show

Utilisation and saturation (gateways, firewalls, load balancers, circuits); diagnostic settings; attacks in progress;
BGP peer state and learned routes; effective routes and effective NSG rules per network interface; private endpoint DNS
resolution; Defender assessments and cost; flow logs when the export has no `networkwatchers/flowlogs` rows; resources
outside `microsoft.network/`, resources the exporting identity could not read, and subscriptions not in the export.
Each maps to a registered rule that answers `unknown` with that reason, to the "What this cannot tell you" panel in the
pane and to `report.md`.

## Documentation

The guides, the runbook, the threat model, the rule catalog and the decision records are on the HCW documentation
site, in the [NetworkEyes add-on](https://docs.hybridcloudworks.com/addons/networkeyes/) section, written in the
`docs/addons/networkeyes/` folder of the website repository
[saulpatinojr/HCW-HybridCloudWorks](https://github.com/saulpatinojr/HCW-HybridCloudWorks). The full App has its own
section at <https://docs.hybridcloudworks.com/apps/networkeyes/>. This repository keeps no `docs/` folder and no wiki
(owner decision 2026-12-21; `scripts/check-docs-governance.py` enforces it). What stays here is what code, tests or
agents read: this README, [`CHANGELOG.md`](CHANGELOG.md), [`VALIDATION.md`](VALIDATION.md),
[`UPSTREAM.md`](UPSTREAM.md), [`INTEGRATION.md`](INTEGRATION.md) (read by the website's guide-drift check) and
[`api/openapi.yaml`](api/openapi.yaml).

## Contributing, security, license

[`CONTRIBUTING.md`](CONTRIBUTING.md) · [`SECURITY.md`](SECURITY.md) · [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md) ·
MIT ([`LICENSE`](LICENSE), [`NOTICE`](NOTICE)). Coding-agent guidance:
[`AGENTS.md`](AGENTS.md), [`CLAUDE.md`](CLAUDE.md).
