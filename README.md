# Hybrid Cloud Works Network Assessment

**The lab edition of the Network Assessment: evaluate an Azure Resource Graph export of your network resources against typed network, resilience and cost rules, in memory, with no cloud connectivity by design.**

[![ci](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/actions/workflows/ci.yml/badge.svg)](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/actions/workflows/ci.yml)
[![security](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/actions/workflows/security.yml/badge.svg)](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/actions/workflows/security.yml)
[![publish-images](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/actions/workflows/publish-images.yml/badge.svg)](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/actions/workflows/publish-images.yml)
[![core-update](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/actions/workflows/core-update.yml/badge.svg)](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/actions/workflows/core-update.yml)
[![python](https://img.shields.io/badge/python-3.15.2%2B-3776AB?logo=python&logoColor=white)](.python-version)
[![image](https://img.shields.io/badge/docker.io-hybridcloudworks%2Fimg--ne--lab--addon-2496ED?logo=docker&logoColor=white)](https://docs.hybridcloudworks.com/addons/networkeyes/lab-host-deployment/)
[![license](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

Upload the JSON that `az graph query` prints for `microsoft.network/*`, or the CSV that Resource Graph Explorer
downloads, and get the topology pattern (hub-spoke, vWAN, mesh, isolated), a findings table with the observed fact and
the field it came from for every finding, the rules the export cannot answer, and a report bundle. The lab **never
connects to a cloud, never asks for credentials and keeps nothing**: an upload is processed in memory, returned only to
the browser session that holds its owner token, and expires after two hours or when deleted. Every finding states what
the export carried, never what is assumed (the observed-state enforcer gates every fact), and the rules that need
metrics, diagnostic settings, BGP state or cost are reported as `unknowns`, in data, not only in prose. It is not for
production.

**Where to try it.** The pane is on the website at [hybridcloudworks.com/tools/network-assessment](https://hybridcloudworks.com/tools/network-assessment).
You can also run it on your own machine with the Quick start below and open
`http://127.0.0.1:8080`. There is no account and nothing to install in Azure: you export, you upload, you read.

![The Network Assessment pane after a run on the built-in sample: seven summary tiles (45 findings, of which 3 critical, 11 high, 19 medium, 10 low and 2 informational, and 11 rules the export cannot answer), a note that the topology is hub-spoke with two hubs and two spokes, and the start of the findings table with its rule, severity, resource, type, category and observed fact columns.](.github/assets/network-assessment-sample-result.png)

*What a run looks like.* The picture shows the built-in fictional sample ("Use the sample export" in the pane), not a
real estate: its subscriptions are `00000000-0000-0000-0000-000000000001` and `…0002`, and every resource is named
`hcw-sample-*`. What you get back is described on the documentation site in [Output bundle](https://docs.hybridcloudworks.com/addons/networkeyes/output-bundle/) (the files
in the report bundle) and [User guide](https://docs.hybridcloudworks.com/addons/networkeyes/user-guide/) (the export commands, what the pane
does, and what an export cannot show).

> **Status:** lab edition, not production. Limitations are recorded in [`VALIDATION.md`](VALIDATION.md). The engine is
> the App's released wheel; every rule's reference link and every compliance-framework reference is marked `[VERIFY]`
> until the owner confirms it ([`NOTICE`](NOTICE)).

## How the pieces relate

```mermaid
flowchart LR
  Core["HCW-NetworkEyes_App<br/>upstream: the engine, the appliance edition on Azure"]
  Wheel["network-assessment-azure-engine<br/>wheel attached to each engine-v* release of the App"]
  subgraph AddOn["HCW-NetworkEyes_AddOn (this repository)"]
    Lab["src/network_assessment<br/>lab edition: ingestion, FastAPI, upload-only, in-memory"]
    Pane["web/<br/>vanilla pane, HCW theme tokens"]
    Lab --> Pane
  end
  Image["docker.io/hybridcloudworks/img-ne-lab-addon<br/>scanned, by digest"]
  Host["lab host<br/>network-assessment.lab.hybridcloudworks.com (port 18082, loopback)"]
  Site["hybridcloudworks.com<br/>/tools/network-assessment (sandboxed pane)"]
  Core -. "publishes on every engine-v* tag" .-> Wheel
  Wheel -. "core-update PR pins it (ENGINE_REF)" .-> Lab
  Lab -- "publish-images.yml on v* tags" --> Image
  Image -- "website repo: addons Ansible role, digest in group_vars" --> Host
  Host -- "frame + status proxy" --> Site
```

The engine comes from the App (`HCW-NetworkEyes_App`) as the `network-assessment-azure-engine` wheel, pinned by URL
on the `# ENGINE_REF` line of `pyproject.toml` and by sha256 in `uv.lock`; `src/network_assessment/engine.py` is the one
place the lab reaches it, and the lab refuses to start without it. The interim copy of the engine this repository
carried until the wheel existed was deleted on 2026-11-08
([ADR-0006](https://docs.hybridcloudworks.com/addons/networkeyes/decisions/0006-the-engine-wheel-is-the-only-engine/),
which supersedes the interim part of [ADR-0001](https://docs.hybridcloudworks.com/addons/networkeyes/decisions/0001-interim-ported-engine/)). What is new upstream, and
what to do about it, is in [`UPSTREAM.md`](UPSTREAM.md); each new engine release arrives
from `.github/workflows/core-update.yml` as a compatible or needs-adaptation pull request. Nothing here can reach Azure:
`tests/security/test_edition_boundary.py` fails the build if anything could, and `publish-images.yml` proves
`import azure` fails inside the built image.

## Connecting the website

| Concern | Where it is defined |
|---|---|
| The catalogue row (`id: network-assessment`), the `/tools/network-assessment` route, the status proxy projection, the pane protocol (`hcw-addon` messages, four states), the sandbox and the `downloads` capability request, the environment table, the copy rules | [`INTEGRATION.md`](INTEGRATION.md) |
| The one site route, pre-render and route-inventory entry | [Website routes](https://docs.hybridcloudworks.com/addons/networkeyes/website-routes/) (documentation site) |
| The API the pane calls (`/api/health`, `/api/config`, `/api/rules`, `/api/sample.*`, `/api/assessments`, bundle and file downloads, delete) | [`api/openapi.yaml`](api/openapi.yaml) |
| Hosting by the website's `addons` Ansible role: image by digest, env table, port 18082 on loopback, container hardening, the human-verification widget and vault key, Docker Hub publishing | [Lab host deployment](https://docs.hybridcloudworks.com/addons/networkeyes/lab-host-deployment/) (documentation site) |
| Threats and controls (in-memory data, owner tokens, limits, fail-closed verification, edition boundary, no path to the host's identity endpoint) | [Threat model](https://docs.hybridcloudworks.com/addons/networkeyes/threat-model/) (documentation site) |

Only public configuration crosses the boundary: the origin and the verification *site key* are public; the verification
*secret* lives in the lab host's vault (`vault_addon_network_assessment_turnstile_secret`), never in the site, Git or
Terraform state.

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
answer `503 turnstile_not_configured` (fail closed). Browser suite: `make e2e` (Playwright chromium). Container:
`docker compose up` (hardened, loopback-only). Export commands for a real estate: the [User guide](https://docs.hybridcloudworks.com/addons/networkeyes/user-guide/).

## Documentation

The guides, the runbook, the threat model, the rule catalog and the decision records are on the HCW documentation
site, in the [NetworkEyes AddOn](https://docs.hybridcloudworks.com/addons/networkeyes/) section, written in the
`docs/addons/networkeyes/` folder of the website repository
[saulpatinojr/HCW-HybridCloudWorks](https://github.com/saulpatinojr/HCW-HybridCloudWorks). This repository keeps no
`docs/` folder and no wiki (owner decision 2026-12-21; `scripts/check-docs-governance.py` enforces it). What stays here
is what code, tests or agents read: this README, [`CHANGELOG.md`](CHANGELOG.md), [`VALIDATION.md`](VALIDATION.md),
[`UPSTREAM.md`](UPSTREAM.md), [`INTEGRATION.md`](INTEGRATION.md) (read by the website's guide-drift check) and
[`api/openapi.yaml`](api/openapi.yaml).

## Repository map

| Path | What |
|---|---|
| `src/network_assessment/engine.py` | The one import point of the engine wheel (rules, model, classifier, normalizer, observed-state enforcer); refuses to start without it |
| `src/network_assessment/ingestion` | `parse.py` (JSON array or `az graph query` envelope, Resource Graph Explorer CSV, portal CSV with the warning), `arg_row.py`; the wheel's normalizer maps the ~20 `microsoft.network/*` types onto its model |
| `src/network_assessment/report` | Summary document, `report.md`, the bundle |
| `src/network_assessment` | The lab application: `config.py` (`NA_*`), `edition.py` (import-time guard), `store.py`, `security/` (verification with hostname binding, headers, CORS, limits, rate limit, content-free logging), `routes/`, `app.py`, `assess.py`, `__main__.py` |
| `web/` | The pane: `index.html`, `app.js`, `styles.css`, `theme.css` (HCW tokens copied with provenance) |
| `samples/` | 48 fictional rows (subscriptions `…0001` hub and `…0002` spokes, `hcw-sample-*`, `eastus2`) in three export shapes, designed so every portable rule fires; results pinned in a test |
| `tests/` | `unit` (incl. ported rule tests, sample expectations, registry invariants), `contract` (OpenAPI two-way), `security` (edition boundary, no secrets, content-free logs), `end_to_end` (manifest, provenance headers), `e2e` (Playwright, with a host page that applies the site's sandbox) |
| [`api/`](api/openapi.yaml) | `openapi.yaml`, the API the pane calls (`tests/contract` keeps it aligned with the implementation two-way) |
| [`INTEGRATION.md`](INTEGRATION.md) | How the website shows this AddOn; the website's guide-drift check reads its catalogue row |
| [`UPSTREAM.md`](UPSTREAM.md) | What changed in the App and what this edition did about it; read it before changing behaviour |
| [`infrastructure/`](infrastructure/README.md) | Dockerfile (two stages, hash-pinned, uid 10001, `HEALTHCHECK`), `versions.env`, `coder/template/main.tf` (`na-guided-lab` on `hcw-lab`) |
| `scripts/` | `rules-doc.py` (generates the rule catalog page for the documentation site, and checks it generates cleanly), `check-docs-governance.py` (no `docs/` folder, Markdown only in the allowed files, relative links resolve), `follow_website_base.py` (moves the base image pin; run by `base-update.yml`), `check_release_version.py` (the release guard: the version places, the tag and the changelog agree; run by `ci.yml`, `make lint` and `publish-images.yml`), `package-repository.{sh,ps1}` |

## Releases and artifacts

A `v*` tag builds the image, proves the edition boundary inside it, scans it (Trivy, HIGH/CRITICAL, fixed only), pushes
`docker.io/hybridcloudworks/img-ne-lab-addon:v<version>` with provenance and SBOM, attests it, and prints the
digest in the run summary. The website pins that digest in its lab-host `group_vars`; the digest is the only coupling.
Before anything is built, a release guard (`scripts/check_release_version.py`) refuses a tag that does not match the
version in the code or whose changelog section is missing, and a manual run of the workflow (the dry run) runs the same
checks first; the steps are in the runbook's [Releasing a version](https://docs.hybridcloudworks.com/addons/networkeyes/runbook/#releasing-a-version-the-dry-run-then-the-owners-tag) section.
Pushing needs the repository variables `DOCKERHUB_ENABLED` and `DOCKERHUB_CONNECTION` ([Lab host deployment](https://docs.hybridcloudworks.com/addons/networkeyes/lab-host-deployment/)); both are set, and `v0.1.0`, `v0.1.1-rc.1`, `v0.1.1` (published 2026-10-27) `v0.1.2` (published 2026-11-05) and `v0.1.3` (published 2026-11-09) were pushed that way. Release `0.1.4` is a rebuild with no change to the lab application, so that the image carries Debian's fixed glibc and clears CVE-2026-19499 and CVE-2026-5435, which Docker Scout found in `v0.1.3` ([website run 45092780931](https://github.com/saulpatinojr/HCW-HybridCloudWorks/actions/runs/45092780931)); it is published by the tag `v0.1.4`, which is the owner's call and is not made by the pull request that prepares it. Release `0.1.5` is another rebuild with no change to the lab application, so that the image carries Debian's fixed `libzstd1` and clears CVE-2026-124851, which the website's weekly image scan found in `v0.1.4` (website issue [2009](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/2009)); it is published by the tag `v0.1.5`, which is the owner's call and is not made by the pull request that prepares it. Release `0.1.6` is another rebuild with no change to the lab application, so that the image is built on `python:3.15.3-slim-trixie` and carries Debian's fixed `glibc` (`2.41-12+deb13u6`), clearing CVE-2026-136270 and CVE-2026-84243, which Docker Scout found in `v0.1.5` ([website run 49742442018](https://github.com/saulpatinojr/HCW-HybridCloudWorks/actions/runs/49742442018)); it is published by the tag `v0.1.6`, which is the owner's call and is not made by the pull request that prepares it.

## What the export cannot show

Utilisation and saturation (gateways, firewalls, load balancers, circuits); diagnostic settings; attacks in progress;
BGP peer state and learned routes; effective routes and effective NSG rules per network interface; private endpoint DNS
resolution; Defender assessments and cost; flow logs when the export has no `networkwatchers/flowlogs` rows; resources
outside `microsoft.network/`, resources the exporting identity could not read, and subscriptions not in the export.
Each maps to a registered rule that answers `unknown` with that reason, to the "What this cannot tell you" panel in the
pane and to `report.md`.

## Contributing, security, license

[`CONTRIBUTING.md`](CONTRIBUTING.md) · [`SECURITY.md`](SECURITY.md) · [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md) ·
MIT ([`LICENSE`](LICENSE), [`NOTICE`](NOTICE)). Coding-agent guidance:
[`AGENTS.md`](AGENTS.md), [`CLAUDE.md`](CLAUDE.md).
