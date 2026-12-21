# Infrastructure

| Path | What |
|---|---|
| `docker/Dockerfile` | The lab image (`docker.io/hybridcloudworks/img-ne-lab-addon`): two stages on one digest-pinned base, hash-pinned dependencies, no pip at runtime, uid 10001, `HEALTHCHECK`, `CMD python -m network_assessment`. `ARG EDITION=lab` is asserted in both stages. |
| `docker/versions.env` | `BASE_IMAGE`, `BASE_DIGEST`, `BASE_PYTHON_VERSION`; CI fails when any `FROM` differs from `BASE_IMAGE@BASE_DIGEST` (the `lint` job in `ci.yml`, and `tests/unit/test_base_image_pin.py` in the regular test run). It follows the website's pin automatically: once a day `.github/workflows/base-update.yml` compares it with the website's `lab-image/versions.env` and, when they differ, opens the pull request that moves it and every `FROM` together (`scripts/follow_website_base.py`); a person only reviews and merges that pull request. `security.yml`'s `base-follows-website` job stays as the second check, on `main` and weekly. |
| `coder/template/main.tf` | Guided workspace template (`na-guided-lab`) on `docker.io/hybridcloudworks/hcw-lab:latest`: pulls the assessment `bundle.zip` once via `x-bundle-token` and opens `code-server` (ADR-0005). |
| `../docker-compose.yml` | Local development only, hardened like the lab host's `docker_container` (read-only root, tmpfs `/tmp`, `cap_drop ALL`, `no-new-privileges`, 512m, 256 pids, one CPU, bridge network, no mounts). |

There is no host or cloud Terraform here and there must not be (AddOn Integration Standard, section 3): the lab host belongs to the
website repository (`lab-host/ansible`, role `addons`), and the Azure appliance belongs to the Core
(`saulpatinojr/HCW-NetworkEyes_App`, its `REFACTOR_APP.md` change set G). Only the per-assessment Coder workspace template (`coder/template/main.tf`) lives here.

The lab application (the engine is the pinned `network-assessment-azure-engine` wheel, installed from the lock with the
other dependencies, ADR-0006) is copied
into `/usr/local/lib/python3.15/site-packages` as a source tree rather than built as a wheel, so no build backend
enters the image. The build stage exports `uv.lock` with `uv export --frozen --format requirements-txt --no-dev
--no-emit-project --no-emit-workspace --no-header` (hashes on by default), using the uv CI uses by digest; that
export is the only input `pip install --require-hashes --no-deps` reads, and uv stays in the build stage. There is no
committed export: `uv.lock` is the one lock, which Dependabot (`uv` ecosystem) updates with `pyproject.toml`. The engine wheel `network-assessment-azure-engine` (a GitHub Release asset of `HCW-NetworkEyes_App`, pinned by URL on the `# ENGINE_REF` line of `pyproject.toml` and by sha256 in `uv.lock`) is adopted, and the ported tree was deleted on 2026-11-08 (ADR-0006; `UPSTREAM.md`).

Image build, Trivy and the `import azure` image check run in CI (`publish-images.yml`); the authoring container had no
Docker daemon (see `VALIDATION.md`).
