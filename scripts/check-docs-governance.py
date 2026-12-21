#!/usr/bin/env python
"""Documentation governance gate (owner decision 2026-12-21; CLAUDE.md "Documentation model").

The long-form documentation of this repository (guides, runbooks, the threat model, the generated rule catalog and the
decision records) lives on the HCW documentation site, https://docs.hybridcloudworks.com/addons/networkeyes/, written
in the `docs/addons/networkeyes/` folder of the website repository saulpatinojr/HCW-HybridCloudWorks. The owner decided
on 2026-12-20 for the Apps, and on 2026-12-21 for the AddOns: "the wiki does not exist anymore and /docs should not
[be] documentation". So this repository has no `docs/` folder and no `wiki/` folder, and Markdown is allowed only in
the files listed in ALLOWED. Every relative link in those files must point at a file or folder that exists, so nothing
points at a page that has moved. Exits non-zero otherwise.

Files that a check reads and that used to sit under docs/ moved out of it: the integration guide is `INTEGRATION.md`
(read by the website's guide-drift check), the API description is `api/openapi.yaml` (read by
tests/contract/test_openapi_routes.py) and the README's screenshot is `.github/assets/`. The pattern is the Cloud
Crawler App's `scripts/check-docs-governance.py`; this repository's list is its own.

uv run python scripts/check-docs-governance.py            # validate (CI: tests/unit/test_docs_governance.py)
uv run python scripts/check-docs-governance.py --root DIR # validate another tree (tests)
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

DOCS_SITE = "https://docs.hybridcloudworks.com/addons/networkeyes/"
SITE_FOLDER = "docs/addons/networkeyes/"
ALLOWED = (
    # the repository's front page, its record of changes and its record of what was checked
    "README.md",
    "CHANGELOG.md",
    "VALIDATION.md",
    # the working log of what changed in the App and what this edition did about it; agents read it first and
    # core-update.yml names it, so it stays here (it was docs/whats-new-upstream.md until 2026-12-21)
    "UPSTREAM.md",
    # the website integration guide: the website's reusable guide-drift check (guide-drift.yml, `guide-path`) reads its
    # pasted catalogue row, so it stays here (it was docs/website-integration/integration-guide.md until 2026-12-21)
    "INTEGRATION.md",
    # community files GitHub reads from the root
    "CONTRIBUTING.md",
    "CODE_OF_CONDUCT.md",
    "SECURITY.md",
    # the working agreements for AI coding agents
    "CLAUDE.md",
    "AGENTS.md",
    # files GitHub itself reads from .github/
    ".github/pull_request_template.md",
    ".github/copilot-instructions.md",
    # a short folder README that says what the folder holds, next to the files it describes
    "infrastructure/README.md",
)
MARKDOWN = {".md", ".markdown", ".mdx", ".rst"}
SKIP_PARTS = {".git", ".venv", "node_modules", "__pycache__", ".pytest_cache", ".ruff_cache"}
LINK = re.compile(r"\]\(<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\)")


def files(root: Path) -> list[str]:
    """Tracked and untracked-but-not-ignored files; a plain walk where git is not available (tests)."""
    try:
        out = subprocess.run(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
            cwd=root,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        listed = [line for line in out.splitlines() if line]
    except subprocess.CalledProcessError, FileNotFoundError:
        listed = [p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()]
    return [rel for rel in listed if not SKIP_PARTS.intersection(Path(rel).parts) and (root / rel).is_file()]


def is_markdown(rel: str) -> bool:
    path = Path(rel)
    return path.suffix.lower() in MARKDOWN or path.name.upper() == "README"


def check(root: Path) -> list[str]:
    problems: list[str] = []
    allowed_present: list[str] = []
    for rel in files(root):
        parts = [part.lower() for part in Path(rel).parts]
        if parts[0] == "docs":
            problems.append(
                f"{rel}: this repository has no docs/ folder; documentation goes on the documentation site "
                f"({DOCS_SITE}), written in the website repository's {SITE_FOLDER} folder, and machine-read data "
                "goes next to the code that reads it"
            )
            continue
        if "wiki" in parts[:-1]:
            problems.append(
                f"{rel}: there is no wiki; documentation goes on the documentation site ({DOCS_SITE}), written in "
                f"the website repository's {SITE_FOLDER} folder"
            )
            continue
        if not is_markdown(rel):
            continue
        if rel in ALLOWED:
            allowed_present.append(rel)
            continue
        problems.append(
            f"{rel}: Markdown outside the allowed list; move it to the documentation site ({DOCS_SITE}), written in "
            f"the website repository's {SITE_FOLDER} folder (see CLAUDE.md 'Documentation model')"
        )
    for rel in allowed_present:
        path = root / rel
        text = path.read_text(encoding="utf-8")
        for target in LINK.findall(text):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target = target.split("#", 1)[0]
            if not target:
                continue
            base = root if target.startswith("/") else path.parent
            if (base / target.lstrip("/")).exists():
                continue
            problems.append(f"{rel}: link target {target!r} does not exist")
    return problems


def main(argv: list[str]) -> int:
    root = Path(__file__).resolve().parents[1]
    if "--root" in argv:
        i = argv.index("--root")
        if i + 1 >= len(argv):
            print("usage: check-docs-governance.py [--root DIR]", file=sys.stderr)
            return 2
        root = Path(argv[i + 1]).resolve()
    problems = check(root)
    for problem in problems:
        print(f"ERROR: {problem}", file=sys.stderr)
    if not problems:
        print(
            "docs governance: no docs/ or wiki/ folder, no Markdown outside the allowed list, "
            "every relative link resolves"
        )
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
