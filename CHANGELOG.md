# Changelog

All notable changes to this repository are recorded here. The format follows Keep a Changelog; versions are semver tags.

## [Unreleased]

### Security

- Three new flaws in SQLite's full-text search, CVE-2026-154739, CVE-2026-154740 and CVE-2026-159452, are reviewed and
  accepted until 2027-01-23 in `.trivyignore.yaml`. SQLite comes with the base image and has no fixed Debian 13 package.
  The lab does not use it: no installed file of the application names it, and importing every module does not load it.

### Fixed

- **A security advisory was named by the wrong number.** The image scan needs Trivy 0.72.0 or later because older
  versions have a flaw in how they install plugins. The notes, a workflow comment and a test message called it
  GHSA-69fq-xp46-6x23, which is another event: the malicious Trivy releases of March 2026. The right number is
  GHSA-8rc5-4fr6-64pw. The version used, 0.76.1, was right and has not changed.

## [0.2.1] - 2026-12-31

Fixes to how the lab handles its visitors' requests, and to how this repository builds and releases. The engine stays
at `network-assessment-azure-engine` 0.1.6, so the same upload gets the same findings. Publishing the image is the tag `v0.2.1`, which is not part of the pull request that prepares this version.

### Security

- **A new engine release is taken only when GitHub's signed record says the App built it.** `core-update.yml` pins
  each release by hash, but a hash only proves that the file has not changed since the pin was written; it does not
  say who made the file. The App attaches build provenance to its releases: a signed record of which repository,
  workflow and tag built them. Nothing here read it. Now `scripts/verify-engine-provenance.sh` downloads the release's
  wheel and that record, checks the hash against `uv.lock`, and has `gh attestation verify` check that the App's own
  `320-release-engine.yml` built it for that tag. It runs before any of the new engine's code runs, and again before
  the pull request is opened. If the record is missing, wrong or cannot be read, the run stops and nothing is adopted.
  It uses no token and needs no new permission. A release older than `engine-v0.1.6` has no such record, so
  `core-update.yml` can no longer be told to go back to one. Ordinary CI runs and image builds are unchanged and make
  no extra download.

### Added

- **One contract test, the same in every add-on.** The four add-ons follow one integration standard, and nothing checked
  that they still do. `tests/contract/addon-contract.json` now lists 22 of its rules (the health answer, the headers,
  the error shape, the limits, human verification, owner tokens, expiry, the log), and `tests/contract/test_addon_contract.py`
  tests each one against the running app, offline, in the `test` job. A failure starts with the rule that is broken.
  Both files are shared with the other add-ons: `tests/contract/addon-contract.sha256` holds their fingerprints, and a
  change made here alone fails with the steps to follow.

### Fixed

- **An unexpected error no longer writes its text to the log, and its answer has the standard headers.** The handler for
  errors nobody planned for ran outside the part that adds the headers. Its 500 answer had none of them, and the server
  then wrote the error's full text and traceback to the container log, where it could quote an upload. The error is now
  caught inside that part. The answer is the same `internal_error`, and the log gets the error's class name only.
- **One slow upload no longer holds everybody else up.** The human-verification call and the assessment ran on the event
  loop (the one thread that answers every request), so while one upload waited, nothing else was answered. That includes
  `/api/health`, which the website reads with a 5-second limit, so a healthy tool could show as unavailable. Both now run
  in threads of their own. This also makes the documented limit of two assessments at once real: before, the second
  always waited for the first. A place is taken before the export is read, so a busy lab answers `503 overloaded` first.
  The request for a guided workspace, which can wait 10 seconds for another service, moved off the event loop too.
- **Three smaller points Cloud Crawler already had right.** An upload that takes more than 30 seconds to arrive is refused
  with `408 request_timeout`; before, it could hold a connection open. A client is counted by its IP address, an IPv6
  client by its /64 network (the block one subscriber gets), and text that is not an address is ignored. JSON nested too
  deep to read, and a refusal from the verification service without reasons, answer `400 invalid_json` and
  `403 turnstile_failed`; both used to answer 500. `src/network_assessment/security/limits.py` is now the same as Cloud Crawler's.
- **A release that is already published is not published again.** `publish-images.yml` builds the lab image on a
  version tag and pushes it to Docker Hub. Two things could have published a version a second time. Pressing
  **Re-run jobs** on an old release run keeps the tag, so the run would have built a new image (every build applies
  Debian's security updates, so it is never the same image twice) and moved the version tag to it. And the **Run
  workflow** box lets a person pick a tag, and such a run was treated as a release, because only the ref was
  checked and not what started the run. Now the workflow asks first, in a step named "This version is not already
  published": `scripts/refuse-published-tag.sh` asks Docker Hub, without signing in, whether `img-ne-lab-addon:vX.Y.Z`
  exists, and stops the run when the answer is yes or when it cannot get an answer. It is the script
  HCW-CloudAssessor_App uses, with only the image name in its header changed. The dry run asks the same question
  about the version it rehearses. A run started by hand is only allowed on `main` (a first step refuses any other
  ref), and every step that can reach Docker Hub now needs the event to be a tag push, not only the ref to be a tag.
  The image is pushed without a tag and gets its `vX.Y.Z` tag last, after the attestation, so a run that stops
  half-way leaves no version tag and can be re-run. The workflow now starts only for a tag of the form `vX.Y.Z`
  (`v[0-9]+.[0-9]+.[0-9]+`), not for any tag that begins with `v`; the release guard already refused every other
  shape. The check covers versions released from this change onward: a re-run uses the workflow as it was when its
  run started, so these release runs must not be re-run while GitHub still offers it (30 days after a run
  started): [v0.1.5](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/actions/runs/47458551003) (until 4 January 2027), [v0.1.6](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/actions/runs/49744764429) (until 15 January 2027), [v0.2.0](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/actions/runs/52446206013) (until 28 January 2027).
  No job is renamed, so the required checks are the same. What to do on a re-run and after a release that stopped
  half-way is in [README.md](README.md), "If a release stops half-way". `tests/unit/test_refuse_published.py`
  holds the script and the order of the steps. No behavior changes for visitors.

### Removed

- **The workflow that would have pushed the Coder template from this repository is removed.** `coder-template.yml` was
  meant to send `infrastructure/coder/template` to the lab's Coder (the service that starts a visitor's browser
  workspace) as the template `na-guided-lab`. It was switched off by a repository variable that was never set, so all
  seven of its runs were skipped, and the settings it needs (`CODER_URL`, `CODER_SESSION_TOKEN`, a `lab` environment)
  do not exist here. The template the lab really runs is the website repository's copy,
  `lab-host/coder/templates/na-guided-lab`, which the lab host publishes itself; switching this workflow on would have
  replaced that copy with this repository's, which differs from it. `iac-validate.yml` still checks the copy kept here, and
  `repository.manifest.json` no longer lists the removed file. No behavior changes.

### Changed

- **Every workflow has a concurrency group and every job a time limit.** A concurrency group is GitHub's rule that
  runs sharing a name go one at a time. A newer push to a pull request now cancels the run on its older commit, which
  nobody needs. A push to `main` is never cancelled: its group is named after the commit, so every merged commit keeps
  a run of its own. A publish is never cancelled and each tag has a group of its own. `core-update` and the `@claude`
  job wait for a run in progress and never cancel it; `@claude` requests on different tickets do not wait for each
  other. If three `@claude` requests land on one ticket while the first is still running, the second is dropped and
  shows as cancelled, because GitHub keeps only one waiting run in a group. Each job that had no `timeout-minutes` has
  one now: about three times its longest successful run of the last 30, and never under 5 minutes (45 for the browser
  tests, because the same step in a sibling repository once took 14 minutes 40 seconds, and for the `core-update` job
  that runs them when it finds a release; 30 for the publish, so that a slow run is not cut between the push and the
  attestation step that follows it; 10 for the `core-update` job that opens the pull request, which has never yet
  run), so a stuck job stops then and not after GitHub's default of six hours. The names of the required checks are
  unchanged. Tests hold both rules. No behavior changes.
- **The `@claude` job sets up Python 3.15, uv and Node.js 26, like `ci.yml`.** It used the GitHub runner's own Python 3.14 and Node.js 24, and the
  runner has no uv. A test keeps the job on the versions `ci.yml` uses. No behavior changes.
- **The `@claude` job writes no credit line and commits under the owner's name.** The owner is the only author of this
  repository. The job now tells Claude never to add a `Co-authored-by`, `Generated with`, `Generated by` or
  `Claude-Session` line, to push its branch and leave the pull request to a session, and it saves commits under the
  owner's GitHub name, not `claude[bot]`. These are the same three settings the website repository's `claude.yml` has
  had since 2026-12-28; this copy lacked them. No behavior changes for visitors.
- **The logo file no longer carries an embedded file-credential record.** `web/logo.svg` held a C2PA record that the
  tool that saved it had added. Only that metadata is gone: the drawing is the same, and the file goes from 8.3 KB to
  0.6 KB. No behavior changes.
- **The README pictures have the new HCW app look.** The banner (`.github/assets/banner.svg`) is redrawn in
  NetworkEyes's own aqua, with the Raincloud logo and the Figtree lettering, and it follows the reader's light or dark
  setting. The sample-result picture shows today's pane with the same built-in sample and the same numbers as before.
  The banner's description and the badge colors follow. The README also names the engine it runs today, `0.1.6` (it
  still said `0.1.5`). No behavior changes.

## [0.2.0] - 2026-12-28

The pane gets the look that the Hybrid Cloud Works website and every HCW app now share: the Raincloud logo, NetworkEyes' own
aqua and the Figtree font. The start screen no longer overlaps itself and the findings table fits its box. The engine moves from
`network-assessment-azure-engine` 0.1.5 to 0.1.6, which rewords its rule texts and changes no rule id, severity or result. The
image is published by the tag `v0.2.0`, which is the owner's call and is not made by the pull request that prepares this version.

### Security

- **`starlette` moves from 1.10.0 to 1.11.2** (reported by a third-party dependency scanner on 2026-12-21). 1.11.2
  stops a route pattern with two parameters in one path segment from backtracking, a denial-of-service fix, and 1.11.1
  anchors route patterns to the true end of the path. No route here uses two parameters in one segment, so no route
  changes behaviour. `uv.lock` was regenerated with `uv lock --upgrade-package starlette` using the pinned uv 0.13.8.
  The same scanner's low-severity "timing attack" note on `turnstile_required` in `config.py` was a false alarm (it
  compared the secret with an empty string, which tells an attacker nothing); the line now reads
  `bool(self.turnstile_secret)`, which means the same and no longer trips the scanner.

### Changed

- **The pane has the new HCW app look.** NetworkEyes's own color (aqua), the Raincloud logo, the Figtree font and a row of
  places that stays in view: Upload, then Summary, Findings, Unknown and Report once there is a result.
  `web/theme.css`, `web/styles.css` and `web/places.js` are the shared design files that every HCW app holds, so they are
  the same in the other AddOns. Each severity has a shape of its own before the word. What the pane does, its words, its
  addresses and what it says to the website are unchanged.

- **The engine is `network-assessment-azure-engine 0.1.6`.** Its rule texts no longer use long dashes, so every rule
  moved up one version and `RULES_VERSION` is `2026.12.1`; no rule id, severity or result changed. The test pins move
  with it, and `UPSTREAM.md` has the entry.

### Added

- **The documentation is on the HCW documentation site now, and a check keeps the `docs/` folder from coming back.**
  The owner decided that the repositories keep no wiki and no documentation folder ("the wiki does not exist anymore
  and /docs should not [be] documentation"; for the Apps on 2026-12-20, for the AddOns on 2026-12-21). The user guide,
  the output bundle, the website routes, the lab-host and guided-workspace deployment pages, the
  appliance pointer, the runbook, the threat model, the rule catalog and the decision records moved to
  https://docs.hybridcloudworks.com/addons/networkeyes/ (written in the website repository's
  `docs/addons/networkeyes/` folder), and `docs/` is gone. Decision record 0002 is not copied there: it is the Cloud
  Assessor AddOn's, and the site links to it. New decision records are written on the site; the next number is 0007.
  What code, tests and agents read stayed, moved out of `docs/`: the working log of upstream changes is `UPSTREAM.md`
  at the root (it was `docs/whats-new-upstream.md`), the website integration guide is `INTEGRATION.md` at the root (it
  was `docs/website-integration/integration-guide.md`; `guide-drift.yml` now passes `guide-path: INTEGRATION.md` to
  the website's reusable check, which reads its catalogue row), the API description is `api/openapi.yaml` (read by the contract
  test), and the README's screenshot is in `.github/assets/`. The new `scripts/check-docs-governance.py`, run by
  `tests/unit/test_docs_governance.py` in the `test` job, refuses any file under `docs/`, a `wiki/` folder, Markdown
  outside a short allowed list, and a relative link in that Markdown that points at nothing. `CLAUDE.md` has a
  "Documentation model" section, and every link and mention of a moved file (README, `AGENTS.md`, `CONTRIBUTING.md`,
  `SECURITY.md`, `NOTICE`, the pull request template, workflow and Dockerfile comments, tests) points at its new place.

### Changed

- **`INTEGRATION.md`'s copy of the website catalogue row now links the documentation site.** Its `docsUrl` was this repository's README; it is now https://docs.hybridcloudworks.com/addons/networkeyes/, matching the website's row after website pull request [2261](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/2261). No behaviour changes.

- **The README is rewritten as a visual front page, with a banner.** It now opens with why a lab edition exists, then
  shows the limits as a number board (5 MB, 5,000 rows, 200 assessments, 120 minutes, 10 uploads per 10 minutes, 2 at
  once, each checked in `src/network_assessment/security/limits.py` and `config.py`), the upload flow and the engine chain as Mermaid diagrams,
  what hedge-free findings mean, and the edition boundary as a table. A new hand-written SVG banner,
  `.github/assets/banner.svg`, shares the NetworkEyes cyan with the App's and adds a "Lab edition" pill. The long
  release history moved into a collapsible block, and the README no longer names the verification provider in prose.

- **The rule catalog is generated for the documentation site instead of kept here.** `scripts/rules-doc.py` prints the
  catalog, or writes it with `--out FILE` (`make rules-doc` writes the site page in a website checkout beside this
  one); `--write` is refused. `--check` no longer compares a committed copy: it generates the page twice in a temporary
  folder and fails unless every rule text is hedge-free and both runs match (`tests/unit/test_rules_doc.py`). The pull
  request template has a line with the command that refreshes the site page.
- **`core-update.yml` takes no file from its bump job any more.** The bump job used to regenerate the catalog, and the
  pull-request job took that one file from its artifact (as bounded plain Markdown). With the catalog gone from the
  repository, the artifact is `pyproject.toml`, `uv.lock` and `outcome`, the two files are still compared byte for byte
  with the ones the pull-request job regenerates, and nothing is copied from it. The bump pull request now asks for the
  `UPSTREAM.md` entry before the merge and the site's catalog page after it.

- **A weekly reminder before an accepted risk runs out.** Each entry in the image scan's accepted-risk register
  (`.trivyignore.yaml`) has an end date (`expired_at`). On that date the scanner stops hiding the finding and the
  register test starts failing on every pull request. The new workflow `.github/workflows/register-expiry.yml` runs
  every Monday at 03:41 UTC (and by hand from the Actions tab). When an entry's date is within 14 days, or already
  past, it opens one issue labelled `image-scan-register` that names each entry and its date and says what to do:
  re-run the scan, delete the entry if a fix exists now, or re-check the reason and move the date forward by at most
  180 days in a reviewed pull request. It never opens a second issue while one is open, and it fails the run if it
  cannot read the register, so a broken register is noticed too. It uses the built-in `GITHUB_TOKEN` only (read the
  code, write issues), so no new credential. The same workflow runs in each HCW repository that keeps such a register.
  It runs on `ubuntu-26.04`, like the other workflows here. An entry passes only with a `YYYY-MM-DD` date and a
  `CVE-` or `GHSA-` id, so nothing else from the file reaches the issue, and the issue says to close it in the pull
  request that removes the entries or moves their dates. GitHub turns off a public repository's scheduled workflows
  after 60 days with no activity, so the register test failing on pull requests stays the second safety net.
  `tests/security/test_register_expiry_workflow.py` checks the workflow's triggers, permissions, runner and pins, and
  runs its script with the real `yq` (mikefarah's, as on GitHub's runners) and stand-in `date` and `gh` programs:
  nothing due, one due, one already past, an issue already open, a missing, empty or unreadable register, and an id
  that is not a CVE or GHSA id. It also proves that the expression `.expired_at + " " + .id` fails with the real yq,
  because yq reads the unquoted date as a timestamp, which is why the step reads `"\(.expired_at) \(.id)"`.

- **The image scan now also lists the findings nobody has decided about yet, and a register records the ones that
  were.** Until now the scan in `publish-images.yml` looked only at HIGH and CRITICAL findings that already have a fix
  (that is the gate, and it still fails the run and publishes nothing when it finds one, exactly as before). Findings in
  the Debian base image that have no fix yet were never shown. A second scan, the register pass, now runs right after
  the gate with the same pinned scanner: it includes the unfixed findings, leaves out the ones accepted in the new
  accepted-risk register `.trivyignore.yaml`, and shows each one left as a warning on the run and in a table in the
  run's summary (`scripts/report_unaccepted_findings.py`). It does not fail the run; if it breaks, the report shows a
  warning. The gate does not read the register,
  so an entry can never hide a finding that has a fix. The register starts with the 14 unfixed HIGH findings of the
  published `v0.1.6` image, each with a reason written for this image and checked against its files, the owner
  `saulpatinojr` and an end date of 2027-01-23; the reasons follow the owner's accepted register in the Cloud Crawler
  appliance and the owner can reject any entry by removing it. Each entry needs an id, a reason of
  at least 12 words, that owner and an end date no more than 180 days ahead, and `tests/security/test_trivyignore_register.py`
  fails on a missing field, a duplicate, or a date that has passed, so a stale decision is read again. The model is the
  one the Cloud Crawler appliance (`saulpatinojr/HCW-CloudCrawler_App`) already uses.
  The register pass runs with its own cache switched off and with database updates skipped, so it reads the database
  the gate just downloaded and cannot fall back to an older saved copy; a test refuses a `trivy.yaml` at the root, a
  Trivy setting for the whole workflow or job, and a second cache folder. `.dockerignore` now leaves out `.cache`.
- **The locale check now also looks for CP1258 in the language variables.** The check in `ci.yml` and
  `publish-images.yml` for CVE-2026-146838 already searched the installed locales for CP1255 and CP1258, but its look
  at `LANG`, `LC_ALL` and `LC_CTYPE` matched only yi_US and CP1255; it now matches CP1258 too, and
  `tests/security/test_image_security_updates.py` requires it.
- **A release guard, the same one Cloud Crawler has.** `scripts/check_release_version.py` checks that all four version
  places name the same version: `pyproject.toml`, `__version__` in `src/network_assessment/__init__.py`, `version` in
  `repository.manifest.json` and the `hcw-addon-network-assessment` entry of `uv.lock`. It runs on every pull request,
  in the `lint` job of `ci.yml` and in `make lint`. In `publish-images.yml` it runs before anything is built. On a `v*`
  tag it also checks that the tag matches that version, that `CHANGELOG.md` has a dated section for it that is not
  empty, that nothing is left under `[Unreleased]`, and that the commit is on `main`. A manual run (the dry run) runs the
  same checks with `--rehearse`, so a green dry run means the tag will pass them too. A tag that fails is refused before
  any image is pushed. That includes a release-candidate tag such as `vX.Y.Z-rc.N`: it publishes nothing, but its name
  is used up, because a pushed tag is never moved or reused. The checkout in that workflow now fetches the full history
  (`fetch-depth: 0`), which the "is the commit on `main`" check needs. Run the script with `uv run`, because it needs
  Python 3.14 or newer. Tests: `tests/unit/test_release_guard.py` and
  `tests/security/test_publish_images_release_guard.py`. How to release is now written down in the runbook's
  "Releasing a version" section (`docs/operations/runbook.md`). That section's two owner lines are guarded: the dry
  run's line waits for the run to finish, and the tag line refuses with `STOP` unless the newest manual run on `main` is
  green on exactly the commit `main` points at.
- **A picture of the tool in the README.** `README.md` now shows the pane after a run on the built-in fictional sample
  (`docs/assets/network-assessment-sample-result.png`, listed in `repository.manifest.json`), with links to the two
  pages that describe what a run gives back. The sample's subscriptions are `00000000-0000-0000-0000-000000000001` and
  `…0002` and its resources are named `hcw-sample-*`; nothing in the picture is real.

### Fixed

- **The start screen of the pane no longer overlaps itself, and the findings table fits its box.** Three faults, all in
  how the pane is drawn (`web/styles.css`, and one class name in `web/app.js`); no text, behaviour or message to the
  website changed.
  - The dashed box you drop a file on sat on top of the paragraph above it and the buttons below it. It is a `<label>`,
    which a browser lays out as part of a line of text unless told otherwise, so its 24px of padding spilled over its
    neighbours. `.dropzone` now has `display: block` and `margin-top: 10px`.
  - "Download sample JSON" and "Download sample CSV" were dark and underlined while "Use the sample export" beside
    them was light. The two downloads are links (`<a class="button secondary">`) and the rule for the light style was
    written for `button.secondary` only. `a.button` and `a.button.secondary` now give links the same look.
  - In the findings table the "Fact" column ran past the right edge of its box and had to be scrolled sideways, even on
    a wide screen. Long names with no space in them (a resource type such as
    `frontDoorWebApplicationFirewallPolicies`, a resource id inside a fact) could not wrap, so the table grew wider
    than its box. The Type and Fact cells now carry the class `wrap` (`td.wrap { overflow-wrap: anywhere; min-width:
    14em; }`), which lets a long name break and keeps both columns readable. On a phone-width screen the table still
    scrolls sideways inside its box, as before.

  The first two rules are the ones Cloud Crawler's pane already has. **The live tool keeps the old look until the next
  release:** the website shows the published image, and a new image is published only when the owner cuts the next
  version tag. This entry does not change the version.

### Security

- **The image scan and the Terraform scan now use Trivy 0.76.1, pinned.** The scanner step
  (`aquasecurity/trivy-action`, pinned at v0.36.0) installs Trivy 0.70.0 unless it is told a version. Trivy 0.72.0
  fixed a path-traversal flaw in how it installs plugins (GHSA-8rc5-4fr6-64pw), and the Cloud Crawler appliance
  already requires 0.72.0 or later and scans with 0.76.1 (`saulpatinojr/HCW-CloudCrawler_App`,
  `scripts/scan-image.sh`). The gate in `publish-images.yml` and the scan in `iac-validate.yml` now pass
  `version: "v0.76.1"`. The action hands it to `aquasecurity/setup-trivy`, which downloads that release and checks it
  against the release's own checksums file. The register pass skips setup and reuses the gate's copy, so one version
  scans both times. Dependabot does not move this value, so it is changed by hand;
  `tests/security/test_trivyignore_register.py` fails if a step that installs Trivy does not pin a version, pins one
  below 0.72.0, or if a step that skips setup names a version it would not install.

- **The image is now checked for the three things that would make three known base-image flaws reachable.** The image
  is built on Debian 13 (`python:3.15.3-slim-trixie`), whose packages carry three HIGH findings that Debian has said it
  will not fix in Debian 13 (it marks them `no-dsa`, meaning "no security update planned"): CVE-2026-119586 in
  `libsqlite3-0`, CVE-2026-91094 in `dpkg` and CVE-2026-146838 in glibc. The scan before publishing reports only
  findings that have a fix, so these three never show there. Each one can only be reached through something this
  image does not have: the `sqlite3` command-line program (the flaw is in its `.recover` command), the `dpkg-source`
  program (it comes with `dpkg-dev`, not with `dpkg`), or a Yiddish locale (`yi_US`), the only one that uses the CP1255
  character set, or a CP1258 one. The `image` job of `ci.yml` (every pull request) and the boundary step of
  `publish-images.yml` (dry runs and tags, before the scan) now run three commands inside the built image and fail
  with an `::error::` line naming the CVE if any of them is there. The locale check also fails if `locale -a` cannot
  run, so a broken check cannot pass by accident. The commands are the ones Cloud Crawler's App already uses.
  `tests/security/test_image_security_updates.py` fails if any of the three is removed from either workflow. Nothing
  in the image changed, and this entry does not change the version.

## [0.1.6] - 2026-12-16

This release republishes the image on `python:3.15.3-slim-trixie` (index digest `sha256:b70a7fb3e60c…`), so that the lab
host can leave `img-ne-lab-addon:v0.1.5`. Docker Scout, in the website's weekly image check, flags `v0.1.5` for two HIGH
vulnerabilities with a fix available, both in `glibc` (the GNU C library, a system package that comes with the base
image): `CVE-2026-136270` and `CVE-2026-84243`, fixed in Debian's `2.41-12+deb13u6`
([website run 49742442018](https://github.com/saulpatinojr/HCW-HybridCloudWorks/actions/runs/49742442018)). `v0.1.5` was
built on `python:3.15.2-slim-trixie`; `main` already moved to the 3.15.3 base on 2026-12-16
([#154](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/154), from `sha256:08a4c22c92b7…`), and the image's
last stage also applies Debian's updates on every publish run. An image that is already published does not change, so
the fix reaches the lab host only through a new build, and a new build is published only by a new tag. The image is
published by the tag `v0.1.6`, which is the owner's call and is not made by the pull request that prepares this
version.

The lab application's own code did not change since `v0.1.5`: `src/` (apart from the version string), the pane
(`web/`) and the samples are identical, and the engine stays `network-assessment-azure-engine 0.1.5`. What landed on
`main` since `v0.1.5` is listed under "Changed" below, plus changes that are not listed separately: the base image move
above, and Dependabot's updates, of which two reach the image (fastapi 0.165.1 to 0.165.2,
[#151](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/151), and uvicorn 0.55.0 to 0.56.0,
[#152](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/152)) and one does not
(`anthropics/claude-code-action` v1.0.295 to v1.0.296 in `claude.yml`,
[#153](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/153)).

The version moves from `0.1.5` to `0.1.6` in `pyproject.toml`, in `uv.lock` (the `hcw-addon-network-assessment` entry
only, written by `uv lock` with uv 0.13.8, the version `ci.yml` pins), in `__version__`
(`src/network_assessment/__init__.py`), in `repository.manifest.json` and in the two sample lines of
`docs/operations/runbook.md`, so `/api/health` and the `X-Addon-Version` header say `0.1.6`.

### Changed

- Dependencies brought up to date (owner request of 2026-12-05). Nothing in the lab application's own code, the pane or
  the engine changed; the engine stays `network-assessment-azure-engine` 0.1.5 (the `# ENGINE_REF` line), and the Cloud
  Assessor, Cloud Crawler and Network Assessment add-ons now lock the same version of every package they share.
  - Python: `pyproject.toml` moves fastapi 0.163.2 to 0.165.1 and uvicorn 0.54.0 to 0.55.0, and `uv lock --upgrade` (uv
    0.13.8, the version `ci.yml` pins) moved every locked package to its newest release the pins allow: annotated-doc
    0.0.5 to 0.0.7, charset-normalizer 3.5.2 to 3.5.3, coverage 7.17.0 to 7.18.0, fastapi 0.163.2 to 0.165.1, filelock
    4.3.1 to 4.3.3, idna 3.20 to 3.21, markdown-it-py 4.2.0 to 4.3.0, opentelemetry-api 1.45.2 to 1.46.1, pip 26.2.2 to
    26.3 and uvicorn 0.54.0 to 0.55.0. Of these, annotated-doc, fastapi, idna, opentelemetry-api and uvicorn are in the
    set the image installs; the rest are test and audit tools. `pip-audit` finds no known vulnerability in the new
    runtime set.
  - GitHub Actions, still pinned by full commit: `actions/setup-node` 7.1.0 to v7.2.0 (`8fccf151`) in `ci.yml` (`e2e`
    job) and `core-update.yml`; `anthropics/claude-code-action` v1.0.291 to v1.0.295 (`55f40d5a`) in `claude.yml`;
    `github/codeql-action` `init` and `analyze` in `security.yml` (commit `38112626`, which is tagged only
    `codeql-bundle-v2.27.6`, commented `# v4`) move to v4.39.5 (`915412ff`), the same commit Cloud Crawler's CodeQL
    workflow already used; and the website's reusable `addon-guide-check.yml` in `guide-drift.yml` from `813fa7ba` to
    `f6ab9569` (the website's `main` today, the pin MigrateOrchestrator already uses), because that file changed on the
    website since the old pin: it now also fetches the two helper scripts the drift check was split into. Every other
    pin was already the newest release; their comments now name the exact version (`# v7.0.1` instead of `# v7`), so a
    reader no longer has to look a commit up to know what it is.

## [0.1.5] - 2026-12-02

This release exists to rebuild the published image so that it carries Debian's fixed `libzstd1` (the Zstandard
compression library, a system package that comes with the base image). On 2026-12-01 the website's weekly image scan
found one HIGH vulnerability with a fix available in the published `img-ne-lab-addon:v0.1.4`:
`CVE-2026-124851` in `libzstd1` at `1.5.7+dfsg-1`, fixed in `1.5.7+dfsg-1+deb13u1`
([website run 46595476556](https://github.com/saulpatinojr/HCW-HybridCloudWorks/actions/runs/46595476556), tracked in
[HCW-HybridCloudWorks#2009](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/2009)). Nothing in this
repository has to change to fix the finding: the image's last stage already applies Debian's updates on every publish
run, with a per-run cache bust so an older upgrade result is never reused, and fails the build if anything is left to
upgrade (the Security entry of `0.1.2` below). An image that is already published does not change, though, so the fix
reaches the lab host only through a new build, and a new build is published only by a new tag. The image is published
by the tag `v0.1.5`, which is the owner's call and is not made by the pull request that prepares this version.

The lab application's own code did not change since `v0.1.4`: `src/` (apart from the version string), the pane
(`web/`) and the samples are identical, and the engine stays `network-assessment-azure-engine 0.1.5`. What landed on
`main` since `v0.1.4` is listed under "Changed" and "Fixed" below, plus changes that are not listed separately: the
base image moved twice to the website's current digest of `python:3.15.2-slim-trixie` (from `sha256:65a65fc7b30b…` to
`sha256:63bb298d2b7b…`, [#132](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/132), then on 2026-12-01 to
`sha256:08a4c22c92b7…`, [#142](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/142)), and Dependabot's
dependency updates, of which one reaches the image (pydantic 2.14.3 to 2.14.4, with pydantic-core 2.50.4 to 2.50.5).

The version moves from `0.1.4` to `0.1.5` in `pyproject.toml`, in `uv.lock` (the `hcw-addon-network-assessment` entry
only), in `__version__` (`src/network_assessment/__init__.py`), in `repository.manifest.json` and in the two sample
lines of `docs/operations/runbook.md`, so `/api/health` and the `X-Addon-Version` header say `0.1.5`. The add-on's own
version now happens to equal the engine's version (`0.1.5`); the two are separate numbers.

### Changed

- **`docs/whats-new-upstream.md` notes that engine releases gain a provenance file**
  ([HCW-NetworkEyes_App#423](https://github.com/saulpatinojr/HCW-NetworkEyes_App/pull/423)). Each `engine-v*` release will
  carry `network_assessment_azure_engine-<version>.intoto.jsonl`, the wheel's build provenance. Nothing here changes:
  the engine is still pinned by URL and by sha256 in `uv.lock`.

### Fixed

- **A Copilot review no longer starts the `@claude` workflow** (the same change as
  [HCW-HybridCloudWorks#1946](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1946)).
  `.github/workflows/claude.yml` also started on a pull request review and on a comment on a line of the diff, so each
  Copilot review started it, and GitHub holds any run that Copilot starts until a person approves it
  ([GitHub changelog, 2025-04-15](https://github.blog/changelog/2025-04-15-upcoming-breaking-changes-and-releases-for-github-actions/)).
  In the website repository every review left held runs and a red "failure" run with no jobs. No review or line
  comment here had asked for `@claude`, so the two triggers are removed. `@claude` still works in an issue and in any
  comment on an issue or on a pull request's conversation tab; to ask about a line, name the file and line in that
  comment. A new test, `tests/security/test_claude_workflow_triggers.py`, fails if either trigger comes back or if
  any way the workflow can start stops checking who wrote the comment or issue.
- **The test that guards who may start the `@claude` workflow no longer has two blind spots**
  ([#140](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/issues/140); the same fix as
  [HCW-HybridCloudWorks#1950](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1950)).
  `tests/security/test_claude_workflow_triggers.py` used to cut the job's `if:` condition into its ways in only where
  a line ended in `||`, so a condition added after `||` in the middle of a line was never checked for the author rule,
  and it read only the `claude` job, so a second job with a weaker condition passed. It now cuts at every `||` outside
  brackets and quotes, requires each piece to name its event and carry the author check, and fails when the workflow
  has any job but `claude`. New test cases feed it edited copies of the workflow text (a bare `contains(...)` after a
  mid-line `||`, a second job) and show both are caught. `.github/workflows/claude.yml` is unchanged; no hole was found
  in it.

## [0.1.4] - 2026-11-23

This release exists to rebuild the published image so that it carries Debian's fixed glibc (the GNU C Library, the
basic system library every program in the image uses). On 2026-11-23 Docker Scout (the scanner behind the website's
gate, which refuses a lab image with a known, fixable vulnerability) found two HIGH glibc vulnerabilities in the
published `img-ne-lab-addon:v0.1.3`, in the packages `libc6` and `libc-bin` at `2.41-12+deb13u4`
([website run 45092780931](https://github.com/saulpatinojr/HCW-HybridCloudWorks/actions/runs/45092780931), tracked in [HCW-HybridCloudWorks#1779](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1779)):
[CVE-2026-19499](https://security-tracker.debian.org/tracker/CVE-2026-19499), a write past the end of a buffer in
`strfmon`, and [CVE-2026-5435](https://security-tracker.debian.org/tracker/CVE-2026-5435), a write past the end of a
buffer in three old DNS debugging functions. Debian fixed both in `glibc 2.41-12+deb13u5`, which arrived with
Debian 13.8 on 2026-11-21. The base image this repository follows, the website's pin of `python:3.15.2-slim-trixie`
(`sha256:65a65fc7b30b…`), was built on 2026-11-05 and Docker Hub still serves that same digest for the tag, so there is
no newer base to move to yet. Nothing in this repository has to change to fix the findings: the image's last stage
already applies Debian's updates on every publish run, with a per-run cache bust so an older upgrade result is never
reused, and fails the build if anything is left to upgrade (the Security entry of `0.1.2` below). An image that is
already published does not change, though, so the fix reaches the lab host only through a new build, and a new build
is published only by a new tag. The image is published by the tag `v0.1.4`, which is the owner's call and is not made
by the pull request that prepares this version.

The lab application's own code did not change since `v0.1.3`: `src/` (apart from the version string), the pane
(`web/`), the samples and the bundled licence texts are identical, and the engine stays
`network-assessment-azure-engine 0.1.5` (rule set `2026.11.1`). What landed on `main` since `v0.1.3` is listed under
"Added", "Changed" and "Fixed" below, plus changes that are not listed separately: the base image moved to the
website's current digest of `python:3.15.2-slim-trixie` (from `sha256:e97b88e416c3…` to `sha256:65a65fc7b30b…`), and
Dependabot's dependency updates, of which two reach the image (fastapi 0.162.0 to 0.163.2 and pydantic 2.14.1 to
2.14.3, with the packages they pull in).

The version moves from `0.1.3` to `0.1.4` in `pyproject.toml`, in `uv.lock` (the `hcw-addon-network-assessment` entry
only), in `__version__` (`src/network_assessment/__init__.py`), in `repository.manifest.json` and in the two sample
lines of `docs/operations/runbook.md`, so `/api/health` and the `X-Addon-Version` header say `0.1.4`. The README's
list of published tags now names `v0.1.3` (published 2026-11-09), which it had missed.

### Added

- **An `@claude` mention now starts Claude Code** (owner request 2026-11-14). A new workflow, `.github/workflows/claude.yml`, runs the Claude Code action when the owner, a member or a collaborator writes `@claude` in an issue, a pull request comment or a review; before this, such a comment did nothing. It signs in with the `CLAUDE_CODE_OAUTH_TOKEN` repository secret (the owner's Claude subscription, not an API key) and needs the [Claude GitHub App](https://github.com/apps/claude) installed on the repository. It follows the [official example](https://github.com/anthropics/claude-code-action/blob/main/examples/claude.yml), with both actions pinned to a commit, the `ubuntu-26.04` runner, a 60-minute limit, a read-only job token (the action writes with the app's own token) and a check on who wrote the comment, because the repository is public. It works only once the file is on `main`, the secret is saved and the app is installed.

### Changed

- **`CLAUDE.md` now says where a new credential is registered** (owner instruction 2026-11-22). A token, key or certificate added here, or a workflow that reads one, gets a row in the website repository's credential register in the same piece of work, which is what puts it on the admin portal's Credentials tab and gives it a renewal reminder ([HCW-HybridCloudWorks#1760](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1760)). The `@claude` sign-in token, `CLAUDE_CODE_OAUTH_TOKEN`, was set up without one and is registered there now. No code changes.

- **`@claude` mentions now run on Opus** (owner decision 2026-11-19). `.github/workflows/claude.yml` passes `--model claude-opus-5-5` to Claude Code through the action's `claude_args` input (the action has no `model` input of its own). Before this, runs used the Claude Code default model for the owner's plan. Opus gives stronger answers on hard tasks and uses the subscription's limits faster; removing the line goes back to the default.

- **The workflow runtime check is brought up to round five, the last planned round: a step whose `shell:` is written but empty now uses the job's or the workflow's default shell** ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). `tests/security/test_workflow_runtime_setup.py` (the test that fails a workflow step which runs Python or Node.js before its job has chosen the version) now matches round five of the check, taken unchanged from the canonical Python copy in HCW-NetworkEyes_App ([HCW-NetworkEyes_App#405](https://github.com/saulpatinojr/HCW-NetworkEyes_App/pull/405)), which works the same way as the website's own check ([HCW-HybridCloudWorks#1726](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1726)); only this repository's lists are its own. In plain terms: A step can carry a `shell:` line with nothing useful in it: `shell:` alone, `~`, `null` (or `Null`, `NULL`), only a comment, `''` or `""`. GitHub's runner then uses the job's `defaults.run.shell`, else the workflow's, exactly as if the line were not there (actions/runner, `ScriptHandler.cs`). The check read such a step as using the runner's plain default shell instead, so a default such as `sudo python3 {0}` (which runs the step with the runner's own Python, through sudo) went unreported. It is now reported, and pipx is read under that default too. Also, a job whose own `defaults.run.shell` is null (`shell:`, `~`, `null` or only a comment, YAML's "no value") now uses the workflow's default, as the website's copy reads it; a quoted `''` or `""` still counts as the job's own empty shell. The owner decided on 2026-11-14 that round five is the last planned round. After it, this check changes only when (1) a real HCW workflow trips it or would get past it, or (2) a reviewer shows a way past it that a workflow could plausibly be written with. Any other edge case a reviewer raises is added to the known-limits list in the test file's header, not to a new round. No workflow here uses these forms, so nothing new is found; the test file grows from 1129 to 1134 cases.
- **The workflow runtime check is brought up to round four: it reads `coproc` and a `shell:` as the runner passes it on, and holds Python to 3.15.2** ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). `tests/security/test_workflow_runtime_setup.py` (the test that fails a workflow step which runs Python or Node.js before its job has chosen the version) now matches round four of the check, taken unchanged from the canonical Python copy in HCW-NetworkEyes_App ([HCW-NetworkEyes_App#403](https://github.com/saulpatinojr/HCW-NetworkEyes_App/pull/403)), which works the same way as the website's own check ([HCW-HybridCloudWorks#1725](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1725)); only this repository's lists are its own. Its `PYTHON_FLOOR` (the lowest Python a set-up step may ask for) moves from 3.15.0 to 3.15.2, the newest 3.15 release and the same minimum this repository's own Python asks for since the owner's decision of 2026-11-14: a set-up step that asks for 3.15.0 or 3.15.1, or a command named `python3.15.1`, is now below the floor, while a line-only `3.15` still means the newest release and passes. It also reads `coproc` (bash's way to start a command in the background, `coproc node x.js`; a name written first, `coproc NAME node x`, is itself the command unless a compound command such as `{ …; }` or `while` follows it), and reads a step's `shell:` the way the runner really passes it on: without a shell, so in `shell: sudo env PATH="$PATH:/usr/bin" bash -e {0}` env gets the literal text `$PATH:/usr/bin` and the step's `python3` is quietly the runner's own from `/usr/bin` (the plain `PATH="$PATH"` form is reported too, to be safe, though env then finds no `bash` and the step stops with exit code 127) ([ScriptHandlerHelpers.cs](https://raw.githubusercontent.com/actions/runner/main/src/Runner.Worker/Handlers/ScriptHandlerHelpers.cs), `ParseShellOptionString`; [ProcessUtils.Unix.cs](https://raw.githubusercontent.com/dotnet/runtime/main/src/libraries/System.Diagnostics.Process/src/System/Diagnostics/ProcessUtils.Unix.cs), `GetNextArgument`). A `shell:` that holds a GitHub expression (a `${{ … }}` value GitHub fills in before the step runs), which only a job's `defaults.run.shell` may do, is read as each value of the job's matrix when it is a `${{ matrix.X }}` and the matrix has no `include`; any other expression cannot be read, so the step is always reported for both Node.js and Python, whatever was set up before it, and a step that runs pipx under such a `shell:` is reported too. None of these forms is used in this repository's workflows, so the check reports exactly what it did before and its lists stay as they were (the one allowed exception, the `core-update.yml` step in `RUNNER_DEFAULT_ALLOWED`, still applies). The test file grows from 1049 to 1129 cases. Test only.
- **The workflow runtime check closes six more ways past it, found by Copilot's second round on the round-3 copies** ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). `tests/security/test_workflow_runtime_setup.py` (the test that fails a workflow step which runs Python or Node.js before its job has chosen the version) is brought up to the canonical Python copy in HCW-NetworkEyes_App at `85fe01c` (Copilot's second round on the ports, `55e94dd`, and a follow-up that makes a one-line mapping's closing bracket match its opening one, `85fe01c`), which works the same way as the website's own check, merged in [HCW-HybridCloudWorks#1723](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1723); only this repository's lists are its own. In plain terms, it now also reports: a bare `python3t`, which is whatever free-threaded Python PATH finds; `env -i` (`--ignore-environment`, `env -`), which clears PATH so the runner's own runtime is found; a later `PATH=$PATH` given to env, which now counts as env reads it (the last `PATH=` wins, so `env -i PATH=$PATH node x` keeps the set-up one); a step listed in `INDIRECT_RUNTIME` whose `shell:` runs through sudo or replaces PATH; pipx given a bare name other than `python3.15` itself (`--python python3.15t`); and a `defaults:` written as a one-line mapping, nested ones included (`defaults: {run: {shell: "python {0}"}}`), which the workflow reader now reads whole instead of stopping on it, stopping only on one YAML refuses (a plain value holding a brace, or braces and quotes that do not balance or do not match). None of these forms is used in this repository's workflows, so the check reports exactly what it did before, and the test grows from 1017 to 1049 cases. It gives the same answers as the canonical copy on the 49,200 generated cases of these changes, the 4,844 nested-sudo cases and the 348 inputs of the round-three review; of the 348, one answer moved with the pre-PR review's fix and moved back with Copilot's second round (`pipx run --python python3.15t x` is reported again). Test only.
- **Python 3.15.2 is now the minimum** (owner decision 2026-11-14). The owner decided that every Hybrid Cloud Works Python repository requires the latest stable release of Python 3.15, which is 3.15.2 (released 2026-10-25). `requires-python` in `pyproject.toml` moves from `>=3.15.1,<3.16` to `>=3.15.2,<3.16`, and `uv.lock` is re-locked with uv 0.13.8, the version CI uses: only the lock's own Python range changed, and no package version moved. The image already runs `python:3.15.2-slim-trixie` (`infrastructure/docker/versions.env`), so it does not change. The engine wheel pinned today (`engine-v0.1.5`, `Requires-Python: >=3.14`) still accepts every Python the project allows, and so will the App's next wheel (`>=3.15.2,<3.16`); `tests/security/test_engine_static_metadata.py` checks that, and its made-up cases now use the project's new range. `docs/whats-new-upstream.md` records the App's matching change. `make setup` and the two quick-start commands in `README.md` now run `uv python pin --no-project 3.15`: `.python-version` still names the line only, `3.15` (the workflows read it), but uv refuses to pin that line against the new range because the line also covers 3.15.0 and 3.15.1, so `make setup` stopped with "The requested Python version `3.15` is incompatible". `--no-project` skips only that check; `uv sync` still picks an interpreter inside the range. The README's Python badge and requirement line say 3.15.2.
- **The workflow runtime check is brought up to round three** ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). `tests/security/test_workflow_runtime_setup.py` (the test that fails a workflow step which runs Python or Node.js before its job has chosen the version) now matches the third round of the check, taken unchanged from the canonical Python copy in HCW-NetworkEyes_App ([HCW-NetworkEyes_App#399](https://github.com/saulpatinojr/HCW-NetworkEyes_App/pull/399)), which works the same way as the website's own check ([HCW-HybridCloudWorks#1722](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1722)); only this repository's lists are its own. In plain terms, it catches more of the ways a step can quietly use the runner's own Node.js or Python. A command written in quotes (`'node' x.js`), with a backslash in it, or run by `eval` or `builtin` now counts. A command run through `sudo` counts as using the runner's own version, because sudo looks programs up on its own fixed list of folders (`sudo env "PATH=$PATH" ...` hands it the job's own list instead). A step whose `shell:` is `python` or `node {0}`, set on the step or in `defaults.run.shell`, runs that runtime. `unset`, `export -n` and `declare +x` (which take a setting away from the programs a script starts) are read, and the last of them in a shell wins. For the Python that `pipx` (a tool that runs Python programs in their own folder) is given, a bare `python3`, a path under `/usr/local/bin`, a path that climbs out of setup-python's folder with `..`, and a pattern the shell would still expand (`python*`, `~/...`) no longer count, and `${{ env.X }}` is worked out one level at a time, as GitHub does. The test's small YAML reader (the code that reads the workflow files) reads values the way YAML does (escapes in double quotes, a comment after a value or a matrix entry, `3.10` read as `3.1`, as GitHub hands it to an action) and now stops with an error on a shape it cannot read (for example `strategy:` written on one line, a YAML anchor or alias, or a matrix item continued on the next line) instead of quietly skipping it. Its one listed exception stays and is still needed: the `core-update.yml` step that checks `uv.lock` with the runner's own Python (standard library only, in a job that holds the App key) is still reported without it. Nothing new is found in this repository's workflows, and it has no composite action, so no workflow changes. The test grows from 699 to 901 cases. Copilot's review of this pull request and of its sister pull requests then found six more ways past the check, and a review of those fixes one more, all closed first in the two canonical copies (the website's JavaScript and HCW-NetworkEyes_App's Python) and copied here unchanged: a `sudo` inside a script that `sudo` already runs (there `$PATH` is already sudo's own list of folders, so `sudo bash -c 'sudo env PATH=$PATH node x'` still gets the runner's Node.js); a PATH replaced or removed for one command (`env PATH=/usr/bin python3 x`, `env -u PATH node x`, `command -p python3 x`, which fall back to the system's default folders); the runner's interpreter named by its folder or by an older version (`/usr/bin/python3`, `/usr/local/bin/node`, `python3.14`); one-line `case` clauses (`case "$k" in a) node x ;; esac`); a `${{ matrix.* }}` in the workflow-level `env:`, which GitHub does not fill in there; pipx under a step's `shell:` that clears or changes `PIPX_DEFAULT_PYTHON` (`shell: env -u PIPX_DEFAULT_PYTHON bash -e {0}`); and free-threaded Python names (`python3.14t`), which were not read as Python at all and now are, against the same floor. None of these forms is used in this repository's workflows, so the check reports exactly what it did before, and the test file grows to 1017 cases.
- **CI, the security workflow, the engine-update workflow and the image build use uv 0.13.8** ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). uv is the tool that installs this project's Python packages and keeps `uv.lock` (the file that records the exact versions installed). 0.13.8 is a patch release of uv with no change to the lock format ([uv's changelog](https://github.com/astral-sh/uv/blob/0.13.8/CHANGELOG.md)), and the App's images and workflows move to it too. `UV_VERSION` in `ci.yml`, the `uv==` lines in `security.yml` and `core-update.yml` and the uv image in `infrastructure/docker/Dockerfile` (now `ghcr.io/astral-sh/uv:0.13.8@sha256:5cc1805e…ac85`, the digest the registry gives for that tag) move together, as the check in `ci.yml` requires. The runbook's lock instructions now say 0.13.8. `uv.lock` is unchanged, `uv lock --check` passes without contacting GitHub, and the image's exported requirements and `security.yml`'s export are byte for byte the same under 0.13.7 and 0.13.8. The README still asks for uv 0.13.7 or newer on your own machine: nothing here needs 0.13.8.
- **The workflows read the uv version as a shell variable** ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). In the four `uv` install steps of `ci.yml`, `python -m pip install "uv==${{ env.UV_VERSION }}"` becomes `python -m pip install "uv==${UV_VERSION}"`. `UV_VERSION` is set once in the workflow's own `env:` block, so the version installed is the same; the difference is that GitHub no longer pastes the value into the script text before the shell runs it (a `${{ }}` expression is filled in first, which zizmor, the workflow security checker, reports as a possible template injection at its strictest setting). The other steps of the same file already wrote it this way. No job name changes.
- **`VALIDATION.md` lists its runs newest first all the way down** ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). The section for the first run ("Run 2026-10-10 (0.1.0, initial)") sat at the top, above every newer run, while the rest of the file runs newest first. It now sits last, just above "Limitations recorded". No words changed; only that section moved.
- **The workflow runtime check is refreshed to round two** ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). `tests/security/test_workflow_runtime_setup.py` (the test that fails a workflow step which runs Python or Node.js before its job has chosen the version) is brought up to the second round of the check, taken unchanged from the canonical Python copy in HCW-NetworkEyes_App ([HCW-NetworkEyes_App#395](https://github.com/saulpatinojr/HCW-NetworkEyes_App/pull/395)), which works the same way as the website's own check ([HCW-HybridCloudWorks#1719](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1719)); only this repository's lists are its own. It now reads a script the way the shell runs it in more places: the script a shell is fed through a heredoc (`bash <<'EOF'`, a block of text handed to a command), the commands a heredoc's text runs with `$(...)`, and `$'...'` strings, while the rest of a heredoc's text and a `$` the shell passes on as text stay plain text. A step that runs `pipx` must hand pipx the Python a set-up step installed: the runner's own (`/usr/bin/python3`, or the Azure CLI's `/opt/az/bin/python3`) and a value the test cannot work out (`"$(command -v python3)"`) no longer count, `${{ steps.<id>.outputs.python-path }}` counts only from an earlier `actions/setup-python` step that is sure to have run, a shell variable set earlier in the script counts only in the same shell, and `sudo` passes the setting on only with `-E` or `--preserve-env`. Composite actions (`.github/actions/<name>/action.yml`, a list of steps that workflows reuse) are checked like a job of their own. A version file is read only when it is a `.python-version`, `.nvmrc` or `.node-version` file inside the checkout, `3.15.x` reads as the 3.15 line, YAML's folded `>` scripts and empty values are read as YAML reads them, and a workflow written in a shape the reader cannot follow (a step list on one line) now fails the test instead of being skipped. Its one listed exception stays and is still needed: the `core-update.yml` step that checks `uv.lock` with the runner's own Python (standard library only, in a job that holds the App key) is still reported without it. Nothing new is found in this repository's workflows, and it has no composite action, so no workflow changes. It also carries the fourth review round's fixes (Copilot on [HCW-NetworkEyes_AddOn#109](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/109), [HCW-MigrateOrchestrator_AddOn#75](https://github.com/saulpatinojr/HCW-MigrateOrchestrator_AddOn/pull/75) and [HCW-MigrateOrchestrator_App#118](https://github.com/saulpatinojr/HCW-MigrateOrchestrator_App/pull/118)): a comment after a block value in `env:` or `with:` (a value written over several lines after `|`) ends the value instead of being read into it; a GitHub expression given to pipx chooses its Python only when it is setup-python's `python-path` output, `env.pythonLocation`, or an `env.X` or `matrix.X` whose value does, and `$pythonLocation` counts only after a set-up step; a runner path written with `.` or `..` (`/usr/bin/../bin/python3`) is still the runner's; and a set-up step under `(a || b) && c` now covers a later step under `a && c`. The test grows from 354 to 699 cases.
- **The workflow check reads every command the website's check reads** ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). `tests/security/test_workflow_runtime_setup.py` (the test that fails a workflow step which runs Python or Node.js before its job has chosen the version) is brought up to the finished copy in HCW-NetworkEyes_App ([HCW-NetworkEyes_App#394](https://github.com/saulpatinojr/HCW-NetworkEyes_App/pull/394)), which works the same way as the website's own check. It now also counts `yarn` and `pnpm` (Node.js programs) and `pytest` and `pipx` (Python programs); a script handed to a shell on the runner (`bash -c '...'`); more words that run the next one (`nohup`, `stdbuf`, `timeout`, `command -p`, `env -S`); and it fails a step that runs `pipx` without telling it which Python to use (`--python`, or `PIPX_DEFAULT_PYTHON`), because pipx otherwise builds its tools on the runner's own Python even after a set-up step. A set-up step with its own `if:` is matched more strictly: only values that stay the same for the whole job are compared by their text (not `env.*`, which an earlier step can change). The test also gains the three lists the other copies have, each empty here and each needing a written reason for any entry: steps whose called script starts a runtime, `pipx` steps kept as they are on purpose, and set-up steps kept below the floor on purpose. No workflow needed a change: the check finds nothing new in this repository's workflows beyond the one step already listed as an exception with its reason (the standard-library `uv.lock` check in the pull-request job of `core-update.yml`), and the scripts they call start no other runtime. The test grows from 121 to 354 cases.
- **Every workflow job that runs Python or Node.js on the runner now chooses the version itself, with one recorded exception** ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). The GitHub-hosted runner (the machine GitHub lends each job) comes with its own Python 3.14 and Node.js 24, older than the program's floors of Python 3.15 and Node.js 26, and four jobs used them. Both jobs of `base-update.yml` (`plan` and `open-pr`) now install the Python that `.python-version` names with `actions/setup-python` before they run `scripts/follow_website_base.py`, and the `bump` job of `core-update.yml` installs Node.js 26 with `actions/setup-node`, under the same condition as its compatibility step, before its browser suite runs `npm`. None of them keeps a cache (files saved from earlier runs), because each job holds a token or hands its result to the job that holds the App key. The action pins are the ones the other workflows already use. The `pull-request` job of `core-update.yml` keeps the runner's own `python3` on purpose for its verify step's lock check (`python3 -I -`): the check uses only Python's standard library (`tomllib`, in every Python since 3.11), and the job holds the App key, so it installs nothing, not even an interpreter; a comment above the call now says so. `tests/security/test_base_update_workflow.py` and `tests/security/test_core_update_app_token.py` check the new steps, and the `adhoc-packages` ignore in `.github/zizmor.yml` follows the `npm install @playwright/test` line from line 189 to 195 of `core-update.yml`.
- **A test fails any workflow step that runs Node.js or Python before its job has chosen the version** ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). `tests/security/test_workflow_runtime_setup.py` reads every file in `.github/workflows` and flags a step that calls `node`, `npm`, `npx`, `python`, `python3` or `pip` as a command before the job has used `actions/setup-node` or `actions/setup-python`, so the runner's own versions cannot come back unnoticed. It is a port of the website's check. Deliberate exceptions are listed in the test, each with its reason; the only one is the `pull-request` job's verify step above, and the test also fails when a listed exception no longer exists. A set-up step with its own `if:` now covers only later steps under the same condition (or one of its top-level `||` terms), a command in backticks counts like one in `$(...)`, an allow-list entry needs a reason, and every set-up step must ask for Python 3.15 or Node.js 26 or newer. A step's condition now counts GitHub's unwritten `success()`, so a set-up step with no `if:` no longer covers a later `always()`, `failure()` or `!cancelled()` step; a quoted `NAME="a b"` prefix, `uv` and `uvx` count; astral-sh/setup-uv counts as setting Python up only with a `python-version`; and an exact version must meet the full floor (Node.js 26.11.0). The `lint` job's setup-python step now runs after an earlier failure too (`if: ${{ !cancelled() }}`), like the lint-tools install that uses it. A path in front of the interpreter (`/usr/bin/python3`) now counts, as do `python3.15.2`, a wrapper's options (`sudo -u nobody`), a command after a `case` pattern, and a heredoc, a comment or a script quoted across lines for a container no longer do; `&&` and `||` of status functions are followed; and a version with trailing text (`26.11.0-rc.1`, `26.11.0.0`) is reported as unreadable.
- **CI, the security workflow, the engine-update workflow and the image build use uv 0.13.7** ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). uv is the tool that installs this project's Python packages and keeps `uv.lock` (the file that records the exact versions installed). It moves from 0.11.32, which cannot download a stable Python 3.15, to 0.13.7, the version the rest of the estate uses. `UV_VERSION` in `ci.yml`, the `uv==` lines in `security.yml` and `core-update.yml` and the uv image in `infrastructure/docker/Dockerfile` (now `ghcr.io/astral-sh/uv:0.13.7@sha256:96f40d39…b490`, the digest the registry gives for that tag) all move together, as the check in `ci.yml` requires. The engine-update workflow's pull-request job takes its uv from the Dockerfile's image, so it follows on its own. The lock's packages are unchanged and the image's exported requirements are byte for byte the same under both versions. uv 0.13.7 needs the engine's static metadata (the next entry) to lock without asking GitHub.
- **uv no longer asks the engine's release address for its metadata** ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). uv 0.13 and later, before re-resolving `uv.lock`, send a HEAD (a request for headers only) to the engine wheel's address on GitHub, and on 2026-11-13 GitHub's signed download link answered it with `401` from a cloud session, so `uv lock` and `uv lock --check` failed. `pyproject.toml` now gives uv the engine's dependency list itself, in a `[[tool.uv.dependency-metadata]]` entry copied from the wheel's own `METADATA` file, its optional `azure` extra included (never installed here), as the Cloud Crawler add-on already does; uv then never contacts the address (a cold-cache `uv lock` made 100 requests, all to PyPI). `uv.lock` gains the entry in its `[manifest]` block and nothing else changes in it; the image's exported requirements are byte for byte the same. The entry's version line carries the marker `ENGINE_METADATA`, and both jobs of `core-update.yml` replace it with the pin before they lock, and the pull-request job's lock check now lets that version, and nothing else in the lock's `[manifest]` block, change. `tests/security/test_engine_static_metadata.py` holds the entry to the pin, the lock and the installed wheel. Dependabot's uv job, which runs a newer uv, is spared the same failure. The runbook explains it under "Keeping uv away from the engine's address", with the steps for a release that changes the engine's dependencies.
- **ruff 0.17.4, aimed at Python 3.15** ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). ruff (the linter and formatter CI runs) moves from 0.17.3 to 0.17.4 in `pyproject.toml` and `uv.lock`, and `ruff.toml` now says `target-version = "py315"`, the Python this add-on runs on, as the Cloud Crawler add-on already does. ruff found nothing new to fix.

### Fixed

- **opentelemetry-api 1.45.2 fixes CVE-2026-126360.** The `pip-audit` check (it looks up every locked Python package in the public list of known security problems) failed on 2026-11-13 because the lock still held `opentelemetry-api` 1.45.1, for which CVE-2026-126360 was published with 1.45.2 as the fix. `uv lock --upgrade-package opentelemetry-api` moves only that package; nothing else in the lock changes. Found during the workflow runtime-check work ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)), not tracked by an issue of its own.
- **The engine bump's lock check now compares the engine's version too** ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). Before `core-update.yml` opens a bump pull request, its pull-request job (the one that holds the App key) reads the regenerated `uv.lock` with a short standard-library Python check and refuses it unless only the engine moved. That check compared the engine's address, its single wheel and sha256, and the version of its static metadata with the new release, but never the `version` on the engine's own `[[package]]` entry, so a lock naming the new wheel under the old version number (or any other) passed. It now fails with "the locked engine is version …, expected …". The check still uses only the standard library on the runner's own Python, as before. `tests/security/test_engine_static_metadata.py` gains two cases (the entry left at the old version, and moved to another version); both were accepted before the change and are refused after it. Each also checks that the refusal names this check, so that a later change to the order of the checks cannot hide it behind another refusal.

## [0.1.3] - 2026-11-09

This release exists so that the public lab runs engine 0.1.5 (`network-assessment-azure-engine`, rule set `2026.11.1`).
Since 0.1.2 the lab adopted engines 0.1.3, 0.1.4 and 0.1.5 on `main`, but the lab host only ever runs a published image,
and only a `v*` tag publishes one. The change visitors will notice: an upload whose resource names contain a word such as
"may" (for example `app-may-gw`) no longer fails with a server error (engine 0.1.4). Rules `AZ-NET-009` and `AZ-NET-019` are
at version 2 with reworded notes (engine 0.1.5). The image also states its licences as `MIT AND Apache-2.0` and carries both
licence texts. This release changes nothing in the lab application but the version string; the entries below landed on
`main` before it.

### Fixed

- **The notes say where the HCW Main Admin App is installed today.** `VALIDATION.md` and the comments in `.github/workflows/core-update.yml` said the App "is being added" to HCW-CloudCrawler_App and HCW-CloudAssessor_App, or would be there "once the owner adds it"; it has been installed there since 2026-11-05. The proof run is tracked on [HCW-CloudCrawler_App#70](https://github.com/saulpatinojr/HCW-CloudCrawler_App/issues/70). Wording only.

- **The image names the licences of its Hybrid Cloud Works code, and carries their texts.** The lab image installs the engine wheel `network-assessment-azure-engine` (Apache-2.0, from `saulpatinojr/HCW-NetworkEyes_App`) beside this repository's own code (MIT), but its label `org.opencontainers.image.licenses` said only `MIT`, and the image held no licence text at all. The MIT License asks for its notice with every copy, and section 4 of the Apache License asks anyone who passes the software on to include the licence and the NOTICE; the released `engine-v0.1.2` wheel ships neither file itself. Now: the label is the SPDX expression (the standard way to write a combination of licences) `MIT AND Apache-2.0`; new `third_party/network-assessment-azure-engine/LICENSE` (a byte-for-byte copy of the App's Apache-2.0 `LICENSE`) and `NOTICE` (the engine package's own, from [HCW-NetworkEyes_App#360](https://github.com/saulpatinojr/HCW-NetworkEyes_App/pull/360)); the `lab` stage copies `third_party/` to `/usr/share/licenses/` and this repository's `LICENSE` and `NOTICE` to `/usr/share/licenses/hcw-networkeyes-addon/`, root-owned and read-only to uid 10001; `NOTICE` names the engine, its copyright holder (Hybrid Cloud Works) and both paths. The `image` job of `ci.yml` and the boundary step of `publish-images.yml` now expect the new label and check that the licence files are in the built image. New `tests/security/test_image_licences.py` pins the label, the licences it names against `LICENSE`, `pyproject.toml` and the installed wheel's metadata, the bundled files, the `COPY` lines and both workflow checks; `repository.manifest.json` lists the new files.

- **`docs/api/openapi.yaml` parses as YAML again.** The `x-bundle-token` header's description held an unquoted `{id}`, which ends the flow mapping it sits in, so a strict YAML parser rejected the whole file; the route contract test reads lines, not YAML, and did not notice. The description is quoted, and `tests/contract/test_openapi_routes.py` now fails on any unquoted description containing a `{`.

### Changed

- **Runs engine 0.1.5** ([pull request 97](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/97)): `network-assessment-azure-engine 0.1.5` (was `0.1.4`). Upstream now checks each rule's remediation and framework notes for hedge words too, and two notes were reworded to say what was observed, so rules `AZ-NET-009` and `AZ-NET-019` are at version 2 and the rule set is `2026.11.1`. `AZ-NET-009` also has a new title, "Azure Firewall with no rule hits or no processed data", matching what it checks. The pinned registry digest, the rule-set version in the tests and the browser test, and `docs/rules/catalog.md` move with it. What the rules find does not change.

- **Runs engine 0.1.4** ([pull request 93](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/93)): `network-assessment-azure-engine 0.1.4` (was `0.1.3`). An upload whose resource names contain a hedge word such as "may" (for example `app-may-gw`) no longer fails with a server error: a hedge word is now excused only inside a customer identifier (a resource name, id or location with no spaces, joined by `-`, `.`, `/` or `:`; descriptions, tags and other customer text are still checked), and a finding that still fails its hedge check is withheld and listed in `unknowns[]` with a fixed reason instead of stopping the assessment ([HCW-NetworkEyes_App#356](https://github.com/saulpatinojr/HCW-NetworkEyes_App/issues/356)). `engine.py` re-exports that reason as `HEDGED_WORDING_REASON`. The evaluation gate test now checks that a hedged finding is withheld, never reported; new tests check that the samples have nothing withheld and that renamed resources give the same findings. Rules and model are unchanged; `docs/rules/catalog.md` changes only its generated provenance line (engine `0.1.3` → `0.1.4`).

- **Ready for engine 0.1.4** ([HCW-NetworkEyes_App#356](https://github.com/saulpatinojr/HCW-NetworkEyes_App/issues/356)): `tests/conftest.py` knows `network-assessment-azure-engine 0.1.4` (model `1.5.0`), and `docs/whats-new-upstream.md` records the upstream fix (a customer's resource name containing a word such as "may" no longer stops the whole assessment; a finding that fails the hedge check is withheld and listed in `unknowns[]`) and the test the bump must rewrite. The summary line of that file now says the lab runs `0.1.3`, as its table already did.

- **Runs engine 0.1.3** ([pull request 91](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/91)): `network-assessment-azure-engine 0.1.3` (was `0.1.2`). Its only change is that the wheel ships its own `LICENSE` and `NOTICE`; rules, model and catalog are unchanged. The licence copies bundled in the image equal the wheel's byte for byte.

- **The engine wheel is the only engine; the interim port is deleted** (ADR-0006). The copy of the App's engine this
  repository carried until the wheel existed (`src/network_assessment/{model,rules,classify}`), its tests, the lab's
  own normalizer (`src/network_assessment/ingestion/normalize.py`) and `PROVENANCE.md` are removed, about 4,800
  lines. `src/network_assessment/engine.py` now imports the `network-assessment-azure-engine` wheel or stops the
  application at startup with `EngineNotInstalled` (it used to fall back to the port quietly), so the `engine` block
  of `GET /api/health` and `GET /api/rules` always names the wheel and its version (`interim-port` and a null version
  no longer occur; `docs/api/openapi.yaml` says so). Nothing an assessment returns changes: the wheel already ran,
  `docs/rules/catalog.md` is unchanged. The lab keeps its own hedge-word list and rule-text check
  (`tests/unit/test_engine.py`); two new tests prove the startup refusal, and one in
  `tests/end_to_end/test_repository_manifest.py` fails if the port or an import of it comes back. `CLAUDE.md`,
  `AGENTS.md`, `README.md`, `CONTRIBUTING.md`, `NOTICE`, the pull request template, ADR-0001 (partly superseded) and
  `docs/whats-new-upstream.md` describe the wheel-only engine.

- **The base image follows the website's current digest** ([pull request 86](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/86)): `python:3.15.2-slim-trixie` moves to `sha256:e97b88e416c3…`, the digest the website's lab image moved to on 2026-11-07 ([HCW-HybridCloudWorks#1585](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1585)), a newer build of the same Debian 13 "trixie" image. Opened by `base-update.yml`, which changes the image reference in `infrastructure/docker/versions.env` and the two `FROM` lines of `infrastructure/docker/Dockerfile`; this changelog entry was added to its pull request by hand.
- **Runs engine 0.1.2** ([pull request 87](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/87),
  [HCW-NetworkEyes_App#352](https://github.com/saulpatinojr/HCW-NetworkEyes_App/issues/352)): the lab now runs
  `network-assessment-azure-engine 0.1.2` (was `0.1.1`). Application Gateway findings now read the WAF policy of each
  listener and path rule, AZ-NET-007 is at version 3 and AZ-NET-025 at version 2, and `/api/health` reports rules
  version `2026.11.0`. The tests' version pins and `docs/rules/catalog.md` moved with it, and the "Current upstream
  state" table in `docs/whats-new-upstream.md` is brought up to date (it still described the interim port).

- **Ready for engine 0.1.2** ([HCW-NetworkEyes_App#352](https://github.com/saulpatinojr/HCW-NetworkEyes_App/issues/352)):
  `tests/conftest.py` knows the model version of `network-assessment-azure-engine 0.1.2` (`1.5.0`), and
  `docs/whats-new-upstream.md` records what changes upstream (WAF policies per listener and path rule; AZ-NET-007 v3,
  AZ-NET-025 v2, `RULES_VERSION` `2026.11.0`) and the version pins the bump pull request will need. Nothing changes in
  the image or the API until that bump.

- **CI lints the workflows and the Dockerfile on every pull request** ([HCW-HybridCloudWorks#1575](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1575)). The required `lint` job now ends with actionlint 1.7.12, zizmor 1.31.1 (offline) and hadolint 2.14.0 (failing at warning), the same pinned releases and SHA-256 digests as the website's CI; CodeRabbit ran these until it was removed on 2026-11-06. `.github/actionlint.yaml` declares the `ubuntu-26.04` runner label, which actionlint 1.7.12 predates.
- **The lint step's downloads retry, and its Dockerfile list cannot hide a git failure** ([HCW-HybridCloudWorks#1575](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1575)), matching the website's job ([HCW-HybridCloudWorks#1580](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1580)). The two `curl` downloads take `--retry 3 --retry-all-errors`, so a passing network error no longer fails the required job; every file is still checked against its SHA-256. The zizmor install keeps pip's own default of five retries (the website's `--retries 3` lowered it and is removed there too). hadolint's file list is written to a file before it is read, so a failing `git ls-files` stops the step instead of reading as "no Dockerfile tracked", and the pathspecs now match `Dockerfile`, `Dockerfile.*` and `*.Dockerfile` only, not any name that merely contains the word.

## [0.1.2] - 2026-11-05

This release exists so that the published image carries `apt 3.0.4`. On 2026-11-05 the website's weekly Docker Scout gate
(a scan of the images the lab host runs) failed the `v0.1.1` image for `apt 3.0.3` / `libapt-pkg7.0 3.0.3`,
CVE-2026-109518, which Debian fixed in 3.0.4 through `trixie-security`
([saulpatinojr/HCW-HybridCloudWorks#1562](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1562)). The fix,
[pull request 79](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/79), is on `main`: the `lab` stage applies
Debian's security updates in a build step of its own, with download retries off and a per-run cache bust, and a local build
proved `apt 3.0.4` inside the image. But the lab host only ever runs a published image, and only a `v*` tag publishes one,
so the fix reaches the host through this release and nothing else.

This pull request changes nothing in the lab application but the version string. What the image carries beyond
0.1.1 landed on `main` before it and is listed below: the engine adoption path (`src/network_assessment/engine.py`,
which runs the released wheel when `uv.lock` pins one and the interim port otherwise), the one additive API change
since 0.1.1, an `engine` block `{source, version}` in the `/api/health` and `/api/rules` responses (already in
`docs/api/openapi.yaml`, under `Engine`), the two-job `core-update.yml`, the base image on Python 3.15 and the daily
base-image follower. `web/` and `samples/` are unchanged since 0.1.1. The version moves from `0.1.1` to `0.1.2` in `pyproject.toml`, in `uv.lock`
(the `hcw-addon-network-assessment` entry only, re-locked with the uv CI uses, 0.11.32), in `__version__`, in
`repository.manifest.json` and in the sample output of `docs/operations/runbook.md`; `/api/health` and the
`X-Addon-Version` header read `__version__`, so they say `0.1.2`. `docs/api/openapi.yaml` keeps its document version
`0.1.0`: the `engine` block was documented there when it was added, without moving that version, and this pull request
adds no route, field or error code. Publishing the image is the tag `v0.1.2`, which is the owner's call
and is not part of this change; after it, the website's `lab-host/ansible/group_vars/all.yml` row for `network-assessment`
(still on `v0.1.0`) takes the new tag and the digest the tag run prints.

### Security
- The published image failed the website's weekly Docker Scout gate on 2026-11-05 for `apt 3.0.3` / `libapt-pkg7.0 3.0.3`
  (CVE-2026-109518, fixed in 3.0.4, published only through `trixie-security`;
  [saulpatinojr/HCW-HybridCloudWorks#1562](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1562)). The
  newest `python:3.15-slim-trixie` digest still ships 3.0.3, so no base bump could clear it. The `lab` stage's Debian
  security update is now a `RUN` of its own that fails the build when it fails (before, an unscoped `|| true` on the
  pip uninstall in the same chain swallowed a failed update or upgrade), runs `apt-get update --error-on=any` and
  `apt-get upgrade` with `Acquire::Retries=0` (the advisory needs a download retry while the base's apt is still the
  one running), and names a per-run `PUBLISH_CACHE_BUST` build argument that `publish-images.yml` and `ci.yml` pass as
  the run id and attempt, so a rebuild never reuses an older upgrade layer. A local build on 2026-11-05 carries
  `apt 3.0.4`. `tests/security/test_image_security_updates.py` pins the shape and the build arguments.

### Changed
- `.python-version` names the minor line only, `3.15` (the Makefile's `uv python pin` likewise), not the exact patch
  `3.15.1`: `actions/setup-python` with `3.15` hands out whichever 3.15.x its image carries (3.15.1 on one run, 3.15.2 on
  the next), the pinned uv 0.11.32 cannot download the other patch, and the exact pin made `uv sync --frozen` fail on
  `main` with `No interpreter found for Python 3.15.1` (run 41754320521). `requires-python` stays `>=3.15.1,<3.16`.

### Fixed
- `core-update.yml` reported the first real bump, [pull request 74](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/74) for `engine-v0.1.0`, as `compatible`
  while its catalog check had refused the wheel: the compatibility step ran `ruff && rules-doc --check && pytest` as
  one list under `set -e`, and bash does not exit on a failure inside such a list, so the refused catalog fell through
  to the browser suite and the step reported success (`pytest` never ran). Each check is now its own line;
  `tests/security/test_core_update_app_token.py` runs the step with stubbed tools that fail one check at a time and
  requires the step to fail. The engine's own differences are unchanged and recorded in `docs/whats-new-upstream.md`.
- `security.yml`'s `pip-audit` job failed on the same pull request with `Dependency not found on PyPI and could not be
  audited: cna-azure-network-engine (0.1.0)`: the engine wheel is a GitHub Release asset, so `--strict` cannot look
  it up. The export the job audits now leaves out the two engine distribution names (`--no-emit-package`); the
  engine's dependencies stay in it, `--strict` stays, and the image's own export keeps the engine.
  `tests/security/test_security_workflow.py` pins both exports.
- `core-update.yml`'s `pull-request` job could never open the bump pull request: its `uv lock --no-build` needs an
  interpreter on the Python line `.python-version` names, the job installs none (by design it runs nothing but its own
  shell and the pinned actions) and `UV_PYTHON_DOWNLOADS=never` keeps uv from fetching one, so every scheduled run since
  2026-11-03 stopped there with `No interpreter found for Python 3.15` (runs
  [41944123703](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/actions/runs/41944123703) and
  [41961781195](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/actions/runs/41961781195)). The lock now runs
  inside the base image every `FROM` of the Dockerfile pins by digest (`versions.env`), with the uv binary from the
  digest-pinned uv image mounted read-only: the CPython the add-on ships with, verified by Docker, as the runner's user,
  with no capabilities and a read-only root filesystem. `tests/security/test_core_update_app_token.py` pins that shape
  and checks that `BASE_PYTHON_VERSION` stays on the line `.python-version` names and inside `requires-python`.
- `core-update.yml` now runs from `main` only, and auto-merge no longer listens to the `bump` job's report. These are
  two High findings from a review of the same two-job workflow in the MigrateOrchestrator add-on
  ([its pull request 57](https://github.com/saulpatinojr/HCW-MigrateOrchestrator_AddOn/pull/57#discussion_r4430793870)),
  and they apply here as merged in pull requests 66 and 67.
  - Main only. A person with write access could start the workflow by hand on another branch (a manual run of
    `core-update.yml` with `--ref` set to any branch other than `main`). The checkouts already took the default branch, but
    the `pull-request` job still ran that branch's copy of the workflow's own shell before minting the App token. Now
    the first step of each job stops the run with an error that names the branch unless it was started on
    `refs/heads/main`, the `pull-request` job's `if:` also requires `main`, and both checkouts take the exact commit the
    run was started for (`github.sha`, instead of the default branch's tip, so the two jobs cannot read two different
    commits). `create-pull-request` is told `base: main`, which it needs when the checkout is a commit. The `bump` job
    has no job-level `if:` on purpose, so a refused run shows as failed rather than skipped.
  - Auto-merge. The outcome file comes from the job that ran upstream code, so a compromised release could rewrite it
    to `success`. Auto-merge now needs the repository variable `CORE_AUTOMERGE` to be `true`, a run that is not a
    probe, and the `pull-request` job's own verification; it never reads the outcome. GitHub merges only after the
    "Protect main" ruleset's required checks (`lint`, `test`, `image`, `package`, `e2e`, `rules-doc`, `pip-audit`,
    `secret-scan`, `dependency-review`) pass on the bump pull request itself. The outcome still picks the label, the
    title, the body text and the not-compatible warning, so when `CORE_AUTOMERGE` is `true` a `needs-adaptation` bump
    also has auto-merge turned on and merges once its checks pass (normally after someone fixes it on its branch);
    select **Disable auto-merge** on the pull request to hold one. `docs/whats-new-upstream.md` says so under "Trust".
  - `tests/security/test_core_update_app_token.py` checks both guards. A dated note on ADR-0004, the deletion plan in
    `PROVENANCE.md`, `VALIDATION.md`, `docs/whats-new-upstream.md` and the workflow's own comments now say the same:
    only a bump whose required checks pass merges, and the outcome picks only the label, the title, the body text and
    the not-compatible warning. Not run on GitHub yet; see `VALIDATION.md`.
- Follow-ups to the engine adoption pull request (#66), from its Copilot review: `docs/api/openapi.yaml` lists `engine` in `Health.required`, and a contract test holds the `Health`, `Engine` and `RulesResponse` schemas to the live responses. The edition-boundary test reads the engine wheel's RECORD text (`Distribution.files` silently leaves out entries whose file is missing) and allows only the package and its own `.dist-info` directory, with no `..`, absolute path or `.pth` file. A cloud SDK named in a dependency's metadata must sit behind exactly one `extra == '<name>'` marker that is false with no extra, so an `or sys_platform == …` marker can no longer slip one in. `core-update.yml` accepts the bump job's `outcome` file only when it is byte-exact. `README.md` and `VALIDATION.md` describe the armed workflow.

### Added
- The lab can run on the released engine wheel, and `core-update.yml` will open the pull request that pins it. Lab code now imports the engine only through `src/network_assessment/engine.py`, which runs the wheel (`cna-azure-network-engine`, or `network-assessment-azure-engine` from the next release) when it is installed and the interim port otherwise; `uv.lock` decides which. `pyproject.toml` carries the marker `# ENGINE_REF none`, so the workflow's next scheduled run pins `engine-v0.1.0` and opens the bump pull request with the HCW Main Admin App. Nothing changes for visitors while the port runs: the routes, responses, rule catalog and samples are the same. The wheel was compared with the port on 2026-10-31: it is **not compatible yet**, for five reasons that are fixed upstream (AZ-NET-007 and AZ-NET-025 ignore a linked WAF policy; 43 rules lack rule-level texts; two remediation texts carry a hedge word; evidence references start with `discovery:` instead of `export:`; smaller ones), so that pull request will be labelled `needs-adaptation` and will not merge: with `CORE_AUTOMERGE` set to `true` auto-merge is turned on for it too, but it waits for the required checks, which fail until the App releases a fix (`docs/whats-new-upstream.md`). New `tests/unit/test_engine.py` states what this edition needs from any engine.
- The `image` job of `ci.yml` checks that the built image runs exactly the Python that `BASE_PYTHON_VERSION` in `infrastructure/docker/versions.env` names, so a base digest that does not hold the Python it claims fails the pull request ([saulpatinojr/HCW-HybridCloudWorks#1386](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1386), "smaller things"). It also prints which engine the image runs.
- The base image now follows the website's pin by itself, so nobody has to remember to move it (issue #49). `.github/workflows/base-update.yml` runs once a day (and on demand), compares `infrastructure/docker/versions.env` with the website's `lab-image/versions.env` and, when they differ, opens one pull request that moves `versions.env` and every external `FROM` line together. A person still reviews and merges that pull request; nothing is merged automatically. How it works: the run reads the website's file at one recorded commit; `scripts/follow_website_base.py` (tests: `tests/unit/test_follow_website_base.py`) checks each value against a strict pattern, refuses a key that appears twice, and edits only those two files; before the pull request is opened, the run asks the registry whether the new digest is an index (one entry that lists every platform) with every platform the old digest had, and the pull request says whether that comparison could be made (it cannot when the registry no longer shows the old digest; then only `linux/amd64` is checked). While a pull request from the run is open and its branch already holds the website's pin, the daily run leaves it alone, so a fix a person pushed to it is not overwritten; when the website moves again the branch is rebuilt, and when the pin is no longer needed the run closes the pull request by deleting its branch. The script stops, and the run goes red with nothing opened, for a different image repository, a different Python minor line (3.14 to 3.15) or a Dockerfile it cannot move completely, because those need a person's decision; `docs/operations/runbook.md` says what to do for each. The pull request is opened by the HCW Main Admin GitHub App exactly as `core-update.yml` does it (repository variable `HCW_MAIN_ADMIN_CLIENT_ID`, repository secret `HCW_MAIN_ADMIN_PRIVATE_KEY`, no environment), so this repository's required checks run on it, and its commit is credited to the App's bot user. `tests/security/test_base_update_workflow.py` pins that credential handling down and runs the two decision scripts against stand-ins for `docker` and `gh`; these are checks made before the first real run, which is the live proof (runbook, "Keeping the base image on the website's pin", and `VALIDATION.md`). `tests/unit/test_base_image_pin.py` fails if `versions.env` and a `FROM` line ever disagree, in the regular `pytest` run as well as in the `lint` job of `ci.yml`. `versions.env` no longer names a Python version in its header comment, because an automatic move would leave that sentence out of date. The workflow, the script and the three test files are copies, byte for byte, of the ones proved live in the Cloud Assessor add-on on 2026-10-27. Background: the website bumped its pin on 2026-10-21 and this repository's `base-follows-website` check then sat red on `main` until a person fixed it by hand ([saulpatinojr/HCW-HybridCloudWorks#1386](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1386)); that job stays as the second line of defence.

### Changed
- **Notes on the HCW Main Admin App now say it is also going on two App repositories.** On 2026-11-04 the owner
  chose to reuse the App for the lockfile workflow of `HCW-CloudCrawler_App` and `HCW-CloudAssessor_App`
  (HCW-CloudCrawler_App issue #70), so once it is installed there it covers six repositories, not four. The
  `core-update.yml` comment and `VALIDATION.md` (key rotation, where the App is installed and the accepted-risk note)
  now say so. Those two repositories use their own private key, so rotating this repository's key is unchanged.
  Comments and documentation only.
- `core-update.yml` is split into two jobs, so the HCW Main Admin App key never shares a job with upstream code. The `bump` job runs the new engine (the pin, the lock, the catalog and the compatibility check) with a read-only `GITHUB_TOKEN` and no secret, and hands over one artifact. The `pull-request` job, on a fresh runner, runs no project code and does not trust the bump job's files (code running there could have rewritten them). It works out the expected pin line itself, regenerates `pyproject.toml` and `uv.lock` from `main` (`uv lock --no-build`, with the uv binary from the image the Dockerfile pins by digest), checks that the new lock differs from `main` only in the engine's entry, and refuses the artifact unless its two copies are byte-identical to the regenerated ones. The catalog, which needs the engine to generate, is the one file taken from the artifact, and only as bounded plain Markdown with no HTML; the pull request's own drift check proves it. Only then does it mint the App token and open the pull request. The bump job's reported outcome picks the label and the body text; auto-merge also needs this job's own verification and `CORE_AUTOMERGE`, and GitHub still waits for the required checks. The wheel is chosen by its exact file name from the two known distributions, and zero or several matches fail the run. `tests/security/test_core_update_app_token.py` pins the design down.
- `GET /api/health` and `GET /api/rules` gain an additive `engine` block, `{source, version}`, which says whether the port or the wheel (and which version) answers. The envelope stays flat, and the status proxy reads nothing new (`docs/website-integration/integration-guide.md`, `docs/api/openapi.yaml`). A test fails when the engine that runs is not the one the `ENGINE_REF` line names, and the `image` job of `ci.yml` makes the same comparison inside the built image.
- `tests/security/test_edition_boundary.py` also reads the installed engine wheel: its imports, endpoints and credential names (all but its `discovery/` live-discovery extra), and its installed files (no `.pth` file, nothing outside its own package). A fresh-process test runs an assessment through the API and checks that no cloud SDK and no `discovery` module was loaded. `adal` and the exact name `azure` join the refused names, and `[project.optional-dependencies]` is checked for extras too. `tests/unit/test_engine.py` lists the hedge words this edition requires and fails if the running engine's enforcer stops flagging one.
- `core-update.yml` reads the wheel's file name from each engine release and rewrites the whole `ENGINE_REF` line, so the first release is pinned under its own (earlier) name and later releases under the new one; it accepts the marker `none` for the first adoption, regenerates `docs/rules/catalog.md` and commits it with `pyproject.toml` and `uv.lock`. `pyproject.toml` sets `[tool.hatch.metadata] allow-direct-references = true`: without it the build refuses the URL pin, so no bump could ever have built.
- `tests/security/test_edition_boundary.py` reads `uv.lock` as data instead of matching text: it refuses any locked cloud SDK package, any dependency on one, any extra requested in `pyproject.toml`, and any cloud SDK named in a dependency's metadata other than behind an extra. The engine wheel names the Azure SDKs of its `[azure]` live-discovery extra in its metadata; this edition never asks for that extra and nothing of it is locked or installed (the image build checks the same).
- `core-update.yml` follows the App's rename of its engine package (the App's pull request for step 4 of the rename of its short code name): the package is `network-assessment-azure-engine`, the wheel file name is `network_assessment_azure_engine-<version>-py3-none-any.whl`, and the bump commit message says so. It stays inert until an `ENGINE_REF` line exists. The README diagram, `PROVENANCE.md` and `docs/whats-new-upstream.md` say the same; statements about the published `engine-v0.1.0` keep the old name, because its files do. No code and no image changed.
- The base image and the Python line move to the website's `python:3.15.2-slim-trixie` pin (Python 3.15), so the
  `base-follows-website` job of `security.yml` is green on `main` again
  ([saulpatinojr/HCW-HybridCloudWorks#1386](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1386)). The
  website moved its `lab-image/versions.env` to Python 3.15 on 2026-10-31
  ([its pull request 1468](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1468)); the daily `base-update.yml`
  run refuses a move between Python minor lines by design ("a person must decide", `scripts/follow_website_base.py`), so
  this is that decision, made by hand in one pull request as `docs/operations/runbook.md` says. Everything that names the
  line moved together: `BASE_IMAGE`, `BASE_DIGEST` and `BASE_PYTHON_VERSION` in `infrastructure/docker/versions.env`
  (`python:3.14.8-slim-trixie@sha256:fbecd461...`, 3.14.8, to `python:3.15.2-slim-trixie@sha256:8c13a3f3...`, 3.15.2);
  both `FROM` lines and the four `python3.14` paths in `infrastructure/docker/Dockerfile`; `requires-python` in
  `pyproject.toml` (`>=3.14.6,<3.15` to `>=3.15.1,<3.16`; the floor is the 3.15 that GitHub's runners carry, below the base as before); `.python-version`, the `setup` target of the `Makefile` and
  the README's quick start (`uv python pin 3.15.1`); `PYTHON_VERSION` in `ci.yml` and `python-version` in
  `security.yml` and `core-update.yml` (`3.14` to `3.15`); and `uv.lock`, re-resolved for CPython 3.15 with the uv CI
  uses (0.11.32): no package version changed, only the wheel lists, and every package with a compiled wheel
  (pydantic-core, charset-normalizer, coverage, msgpack, tomli) has one for CPython 3.15 on PyPI, so nothing is built from
  source. The runbook's table, the script's docstring and `base-update.yml`'s comment now give the next move (3.15 to
  3.16) as their example. The `image` job of `ci.yml` already compares `python --version` in the built image with
  `BASE_PYTHON_VERSION`, so a digest that is not the Python the line says fails there. Checked on the owner's Windows
  workstation: the image builds on the new base, runs Python 3.15.2, keeps its edition boundary and licence label, answers
  `/api/health` and accepts the sample export; 496 tests pass at 97 percent coverage; the `lint` job's `FROM` check, the
  `base-follows-website` comparison and `scripts/follow_website_base.py --check` (`changed=false`) all pass against the
  website's current file. Playwright was not run here; see `VALIDATION.md`.

## [0.1.1] - 2026-10-27

This release exists so that the published image states its open-source licence. The Dockerfile has set the image label
`org.opencontainers.image.licenses=MIT` since [pull request 47](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/47) (a label is a line of text stored inside
the image that registries and scanners read), but a label reaches Docker Hub only when a release tag is pushed. The images
published so far (`v0.1.0`, `0.1.0` and the release candidate `v0.1.1-rc.1`) were built without it, so this is the first
image that carries it (issue [50](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/issues/50)).

The lab application itself does not change. `src/`, `web/` and `samples/` are the same as in 0.1.0 except for the version
string, so the routes, settings, rules and responses are as before. What changed since 0.1.0 is how the image is built and
kept up to date, the workflows around it, the Coder template and the documents, as listed below. The version moves from
`0.1.0` to `0.1.1` in `pyproject.toml`, in `uv.lock` (the `hcw-addon-network-assessment` entry only), in `__version__`, in
`repository.manifest.json` and in the sample output of `docs/operations/runbook.md`; `/api/health` and the
`X-Addon-Version` header read `__version__`, so they say `0.1.1`. `docs/api/openapi.yaml` keeps its document version
`0.1.0`, because no route, field or error code changed. The image was published on 2026-10-27 by the tag `v0.1.1` (digest
`sha256:338e0e035d053b918f6840bab6eb5871eb739f4d132a076d9497fec54a162635`;
[release](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/releases/tag/v0.1.1)).

### Changed
- A manual run of the publish workflow (`publish-images.yml`) is now a true dry run: it builds, checks and scans the image but never pushes, because only a `v*` tag does. Before, the gate step looked only at the repository variables, so a manual run on `main` went on to the Docker login ([pull request 51](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/51)).
- `core-update.yml` opens its bump pull request with a short-lived GitHub App token (`actions/create-github-app-token`, pinned to v3.3.0; the HCW Main Admin App, installed on this repository: its client ID is the repository variable `HCW_MAIN_ADMIN_CLIENT_ID`, which is not a secret, and its private key is the repository secret `HCW_MAIN_ADMIN_PRIVATE_KEY`, which is never printed; the job no longer runs in an environment) instead of `GITHUB_TOKEN`. The token step names this repository (`repositories: ${{ github.repository }}`) and sets no `owner`, so even an empty value could only fall back to this repository, never to every repository the App is installed on. Why: a pull request opened with `GITHUB_TOKEN` starts no workflow, so the required checks of the `Protect main` ruleset would never run on it and it could not merge. The token is minted for this repository only, with Contents and Pull requests write, after the compatibility check and just before the pull request is opened; `GITHUB_TOKEN` is now `contents: read` only. Because the App's pull request starts this edition's own CI, the "do not trigger other workflows" comment is gone; the compatibility check in the run still decides the label (since the main-only entry under Fixed, it no longer decides whether auto-merge is requested). Turning on auto-merge no longer fails the run when the repository setting "Allow auto-merge" is off; it warns and leaves the pull request to merge by hand. A manual run with `probe=true` mints the token, makes a read-only call and lists the repositories the token covers (the run fails unless that is this repository only), and opens no pull request and asks for no auto-merge even when a newer release exists, to prove the credential while the workflow is still inert (no `ENGINE_REF` line yet). `tests/security/test_core_update_app_token.py` pins all of it (no `GITHUB_TOKEN` passed to `create-pull-request`, the token step first, the HCW Main Admin variable and secret, the token limited to this repository, exactly the two permissions, SHA pins, and none of the old credential names left). To rotate the key, generate a new private key on the settings page of the App (https://github.com/settings/apps), replace the repository secret `HCW_MAIN_ADMIN_PRIVATE_KEY` in every repository that holds the key (this one: https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/settings/secrets/actions; the App is installed on the four add-on repositories, so check the other three), then delete the old key on the settings page of the App. The settings page can hold several keys, so a separate key per repository lets you revoke one without touching the others.
- The lab image repository on Docker Hub is renamed from `hybridcloudworks/hcw-addon-network-assessment` to `hybridcloudworks/img-ne-lab-addon` (owner naming convention `img-<short name>-<job>-<type>`, 2026-10-25), and its tag is now the full release tag (`v0.1.0`, not `0.1.0`). `publish-images.yml` (`IMAGE`, the tag, the image title label), the local `:dev` build tag, the README and the deployment and integration documents follow. The container name on the lab host (`hcw-addon-network-assessment`) is **not** changed: the website's host role owns it. Nothing is published by this change; the next `v*` tag pushes to the new name once the Docker OIDC connection allows it (`docs/deployment/lab-host.md`, step 4).
- Hardening: the last step of `publish-images.yml` printed the release version straight into a shell command (`echo "image_tag: ${{ steps.version.outputs.version }}"`). The version comes from the pushed tag's name, so a crafted tag name could inject a command. It now reaches the shell through the environment variable `IMAGE_TAG` and is printed as `"${IMAGE_TAG}"`. This was already present before the rename; only people with write access can push tags.
- `docs/website-integration/integration-guide.md` follows the website after hybridcloudworks.com#1359 (issues #1353 and #1354, owner decisions of 2026-10-24): the row now holds `downloads` and `clipboard-write` (it held `navigate` and `downloads`), the frame address carries `?theme=dark|light` read once from the site's theme, the clipboard grant is write only, and the row copy is taken from website commit b0cf0055.
- `docs/website-integration/integration-guide.md` now follows the website's real catalogue row. The row pasted into it was
  written before the row shipped and had drifted: 6 of its 10 fields differed from the website's (title, summary, pane
  path, technology, status and capabilities, plus the `comingSince` and `comingReason` fields). The block is now a copy
  of the website's current row, with the website commit it came from, and says the website is the authority. The guide
  also says that the site frames `origin + panePath` with no `?theme=` parameter (the pane still honours one), and that
  the site grants `navigate` and `downloads` where this AddOn asked for `downloads` and `clipboard`; the owner confirms
  whether that is intended. Compared field by field with a script on 2026-10-24: 0 of 10 now differ.
- `.github/dependabot.yml` groups `pydantic` and `pydantic-core` so they arrive in one pull request. pydantic requires one exact `pydantic-core`, so a `pydantic-core` bump on its own cannot resolve; the same failure closed the App repository's Dependabot pull requests.
- Dependency updates pass CI as Dependabot opens them. Its `pip` updater rewrote `pyproject.toml` and the committed
  `requirements.lock.txt` but never `uv.lock`, so every one of its pull requests failed the export check (#16 to #19).
  `.github/dependabot.yml` now uses the `uv` ecosystem, which moves `pyproject.toml` and `uv.lock` together. The
  committed export is gone: the image's build stage runs `uv export --frozen` from `uv.lock` with the uv CI uses, by
  digest, and still installs with `pip --require-hashes --no-deps`; uv never reaches the lab stage. CI checks
  `uv lock --check` and that the Dockerfile's uv is `UV_VERSION`; `pip-audit` audits the same export.
- Base image `python:3.14.8-slim-trixie` by digest, the website's current pin (CONTRACT-DECISIONS item 20). There is
  no docker Dependabot entry: the base follows the website, and the uv image follows `UV_VERSION`. CI builds the
  image on every pull request, resolves the uv digest for `UV_VERSION` rather than trusting any digest, and a weekly
  job flags the base drifting from the website's pin.
- The base image digest follows the website's current pin again (`python:3.14.8-slim-trixie@sha256:fbecd461...`, same
  tag, newer build; `versions.env` and both `FROM` lines). The website rebuilt on it on 2026-10-21; `security.yml`'s
  `base-follows-website` job, which runs on `main` and weekly only, had been red on `main` since its first run after
  that (2026-10-24). An image built from the next tag uses the current base; a tag already published keeps the base
  it was built on.
- The lab image states its open-source licence in the form registries and scanners read.
  `infrastructure/docker/Dockerfile` sets `org.opencontainers.image.licenses="MIT"` on the final stage (the SPDX id
  of `LICENSE`, the MIT License). The `image` job in `ci.yml` fails when the built image lacks the label or `LICENSE`
  stops being MIT, and the pre-publish check in `publish-images.yml` fails when the image about to be pushed lacks it.
  The `labels:` input of `publish-images.yml` must not set this label: it would override the Dockerfile's. The image
  tags on Docker Hub on 2026-10-26 (`0.1.0`, `v0.1.0` and `v0.1.1-rc.1`) were built without the
  label and are not changed; the label reaches Docker Hub with the next tagged release, which is `v0.1.1`.
- Dependencies moved to newer releases through Dependabot (between 2026-10-16 and 2026-10-24). In the image: fastapi
  0.143.0 to 0.156.8 ([34](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/34)), starlette 1.7.0 to 1.9.0 ([24](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/24), [29](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/29)), pydantic 2.14.0 to 2.14.1 with
  pydantic-core 2.50.0 to 2.50.1 ([25](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/25)); uvicorn stays at 0.54.0. Development only, not in the image: ruff 0.17.1
  ([26](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/26)), certifi 2026.10.19 ([28](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/28)), filelock 4.2.4 ([23](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/23), [36](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/36)), pip 26.2.2 ([30](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/30)), platformdirs
  4.13.5 ([22](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/22), [35](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/35)) and pluggy 1.7.0 ([27](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/27)).
- The Coder template (`infrastructure/coder/template/main.tf`, pushed to Coder by `coder-template.yml`; it is not part of the
  image) had two fixes after 0.1.0. [14](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/14): `assessment_id` gets a placeholder default (all zeros) and `bundle_token` gets an
  empty default and can be changed, so that `coder templates push` accepts the template (the reason the commit gives).
  [15](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/15): the parameter values reach the workspace start-up script as agent environment variables instead of being pasted
  into the script text, the bundle download runs only when a token and a real assessment id are present, and the template's
  one `local.default_image` replaces a second copy of the workspace image digest.
- README: the "Where to try it" paragraph no longer says the pane will appear once the first image is published (the website
  lists the tool as available and its status route answers), and "Releases and artifacts" no longer says the push is
  skipped until the Docker connection is enabled (both repository variables are set, and `v0.1.0` and `v0.1.1-rc.1` were
  pushed).

### Added
- `.github/workflows/guide-drift.yml` switches on the website's check that this repository's integration guide still says what the website says (website issue saulpatinojr/HCW-HybridCloudWorks#1356). It calls a reusable workflow (a workflow that another repository can call, like a function) from the website repository, pinned to a full commit, and compares the catalogue row pasted into `docs/website-integration/integration-guide.md` with the website's row for `network-assessment`, field by field. It runs on pull requests that touch the guide or this workflow, every Monday at 06:35 UTC and on demand. It holds no secret and has `contents: read` only. To switch it off, delete the file. How to read a failure: https://github.com/saulpatinojr/HCW-HybridCloudWorks/blob/main/docs/runbooks/addon-guide-drift.md
- **`docs/whats-new-upstream.md`**: the running record of what changed in the App and what this edition has to do about it, with the state of the engine release (`engine-v0.1.0`, published 2026-10-12, not adopted yet) and the adoption steps. `CLAUDE.md`, `AGENTS.md`, `README.md`, `PROVENANCE.md`, `VALIDATION.md` and `infrastructure/README.md` no longer say the wheel is still to be published. Listed in `repository.manifest.json`.

## [0.1.0] - 2026-10-11

The first release: the tag `v0.1.0`, commit `9a60477`. The entries below are the ones in this file at that tag, unchanged;
everything added to this file afterwards is under 0.1.1 above.

### Changed
- Repository hygiene: `.github/dependabot.yml` groups GitHub Actions updates under `all-actions` and removes the unused `/tests/e2e` npm entry; `infrastructure/docker/Dockerfile`, `README.md`, and `CLAUDE.md` updated to match `HCW-NetworkEyes_App` and `ADR-0005`.
- README: a "where to try it" paragraph for new visitors; the diagram says the engine wheel is attached to each `engine-v*` release of the App. `core-update.yml`'s checkout no longer persists credentials (two Authorization headers made GitHub answer `400` to `create-pull-request`'s push in the Migrate App's `rules-refresh`).
- **Upstream is `saulpatinojr/HCW-NetworkEyes_App`** (owner decision 2026-10-10: the Core lineage was merged back into the App, which now holds the engine package and its `engine-v*` releases). `core-update.yml` watches that repository and pins the engine as the GitHub Release wheel asset by URL, so `uv lock` records its sha256 and the image's `pip install --require-hashes` keeps verifying it (a git+https pin cannot be hash-checked); no PyPI step is needed for adoption. Provenance headers, `PROVENANCE.md`, the governance files and the docs name the App; ADR-0001 and ADR-0004 carry an amendment note.

### Added
- **Always-on guided workspace handoff (ADR-0005):** `POST /api/assessments/{assessment_id}/workspace` (`202 Accepted`) issues a single-use, 10-minute `x-bundle-token` (`AssessmentStore.issue_bundle_token` / `redeem_bundle_token`) scoped to `GET /api/assessments/{assessment_id}/bundle.zip` and returns a workspace launch descriptor (`CoderWorkspaceProvider` in `src/network_assessment/workspace.py`). Supports both direct upstream API provisioning (when `CODER_SESSION_TOKEN` is set) and browser-session auto-create deep links (`https://coder.lab.hybridcloudworks.com/templates/na-guided-lab/workspace?mode=auto&...` by default). `/api/health` and `/api/config` report `"workspace": "coder"` and `"workspace"` in `CAPABILITIES`. Added `#open-workspace` ("Open in lab workspace") to `web/index.html` and `web/app.js`, the ADR-0032 / LAB-5 hardened Linux container Coder template `infrastructure/coder/template/main.tf` (`tcp://coder-docker-proxy:2375`, `user = "65534:65534"`, `HOME = "/tmp/home"`, `module "code-server"` with `subdomain = true`, `/usr/local/libexec/hcw-boot/hcw-boot network-assessment` + `python3 -m zipfile -e`), `.github/workflows/iac-validate.yml`, `.github/workflows/coder-template.yml`, `docs/deployment/coder.md`, and `docs/adr/ADR-0005-always-on-guided-workspace-handoff.md` (with appliance team handoff notes; core engine under `src/network_assessment/{model,rules,classify}` untouched).
- Code scanning: the e2e host page accepts only a loopback `?addon=` origin for the frame and the message filter, and the unit test asserts the exact `script-src` and `frame-src` source lists instead of a substring (closes the three CodeQL alerts raised on #5; test and harness code only, no runtime change).
- Interim ported engine (ADR-0001, `PROVENANCE.md`) from `saulpatinojr/HCW-NetworkEyes_App` at `5d3b914`: the
  observed-state enforcer (verbatim), the trimmed findings model (`ObservedState.state`, `remediation`, `learn_url`,
  `rule_version`), the lab topology model `lab-1.0.0` (26 Azure classes plus `AzureFirewallPolicy`,
  `AppGatewayWafPolicy`, `FlowLog`), the topology classifier, the traffic-direction taxonomy and the framework
  mappings as data.
- Rule registry (`@rule`, `RULES`, `RULES_VERSION = "2026.10.0"`, `evaluate()` with `rule_id:resource_id` dedup and the
  enforcer on every fact): AZ-NET-001..007, 011 (re-derived from `ipConfigurations`), 012, 014, 018 ported from Engine A;
  AZ-NET-020..033 ported from Engine B as typed rules; AZ-BCDR-001..005 ported plus 006/007; AZ-COST-001/004 ported
  without the price table; AZ-NET-008/009/010/013/015/016/017/019 and AZ-COST-002/003/005 registered live-only and
  reported in `unknowns[]`. `docs/rules/catalog.md` generated by `scripts/rules-doc.py` with a CI drift check;
  `GET /api/rules` serialises the registry.
- Ingestion: JSON array or `az graph query` envelope (BOM strip, paged warning), Resource Graph Explorer CSV with JSON
  cells, the portal "All resources" CSV accepted with the "no properties column" warning (property rules answer
  unknown); 5 MB / 5,000-row caps; `invalid_export` for anything that is not an export; the normalizer maps ~20
  `microsoft.network/*` types onto the model, resolves references by id within the export, warns on unresolved ones,
  counts network interfaces and lists unmapped types.
- Lab application `src/network_assessment` 0.1.0 (FastAPI 0.143.0, uvicorn 0.54.0, pydantic 2.14.0): `NA_*` settings
  (numeric settings bounded by `MAX_SETTING`), import-time edition guard, in-memory store, human verification with
  `action` echo and `NA_PUBLIC_HOST` hostname binding, fail-closed posture (`NA_ALLOW_NO_TURNSTILE=1` local only),
  security headers with configurable `frame-ancestors`, exact-origin CORS, streamed body cap, per-client token bucket
  (`NA_TRUST_PROXY` for `X-Forwarded-For`), concurrency bound (`503 overloaded`), content-free JSON logs, the flat
  `/api/health` envelope with `rules`, `model` and `limits`, and the documented route set with the error envelope.
- Outputs: summary (counts, topology pattern, findings by severity, unknown rules, versions), `findings[]`,
  `resources[]` with the facts the rules read, `unknowns[]`, `report.md`, `report.json`, `bundle.zip` (README.md,
  report.md, findings.json, topology.json, summary.json, rules.json, NOT-FOR-PRODUCTION.md).
- Vanilla pane (`web/`) with the HCW theme tokens, `?theme=` selection, the `hcw-addon` message bridge
  (`loading | ready | working | unavailable`), upload preview, summary tiles and topology pattern, findings table with
  severity and category filters, resource detail drawer, unknowns panel, "What this cannot tell you" panel, report and
  resources tabs, bundle download, "Copy report" fallback, immediate delete and the expiry line.
- Samples (48 fictional rows in two subscriptions, three export shapes) designed so every portable rule fires; results
  pinned in `tests/unit/test_sample_expectations.py`; unit (incl. ported rule tests), contract (OpenAPI two-way),
  security (edition boundary, no secrets, content-free logs), manifest/provenance and Playwright suites.
- Docs (website integration, routes, API, lab host, appliance pointer, runbook, threat model incl. the host identity
  endpoint, user guide with the owner-pasteable export commands, bundle, generated rule catalog, ADR-0001..0004),
  hardened two-stage Dockerfile on the website's base-image digest, local compose, SHA-pinned `ci`, `security`,
  `publish-images` (Docker Hub by OIDC, Trivy before push, image-level boundary check) and inert `core-update`
  (watches the Core's `engine-v*` releases) workflows, Dependabot, CODEOWNERS, PR template.
