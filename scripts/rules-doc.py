#!/usr/bin/env python
"""Generate the rule catalog page from the rule registry, or check that it generates cleanly (CI).

The catalog is published on the HCW documentation site, https://docs.hybridcloudworks.com/addons/networkeyes/rule-catalog/,
written in the website repository saulpatinojr/HCW-HybridCloudWorks (`docs/addons/networkeyes/rule-catalog.md`). It
is not kept in this repository (owner decision 2026-12-21; CLAUDE.md "Documentation model"), so this script writes to
standard output or to a file you name, and its check generates the page twice in a temporary folder instead of
comparing it with a committed copy.

uv run python scripts/rules-doc.py              # print the catalog to stdout
uv run python scripts/rules-doc.py --out FILE   # write it to FILE, for example the site page in a sibling checkout:
    uv run python scripts/rules-doc.py --out ../HCW-HybridCloudWorks/docs/addons/networkeyes/rule-catalog.md
uv run python scripts/rules-doc.py --check      # exit 1 unless every rule text is hedge-free and the page generates
                                                # the same way twice (CI; tests/unit/test_rules_doc.py)
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SITE_PAGE = "../HCW-HybridCloudWorks/docs/addons/networkeyes/rule-catalog.md"
sys.path.insert(0, str(ROOT / "src"))

from network_assessment import engine  # noqa: E402
from network_assessment.engine import RULES_VERSION, TOPOLOGY_MODEL_VERSION, assert_text_is_hedge_free  # noqa: E402


def _provenance() -> str:
    return (
        f"Provenance: the rules come from the engine wheel `{engine.SOURCE}`, released by "
        "`saulpatinojr/HCW-NetworkEyes_App` and pinned in `pyproject.toml` (the `ENGINE_REF` line). Titles, facts "
        "and remediation are hedge-free (the observed-state enforcer gates them)."
    )


def doc() -> str:
    rules = engine.rule_list()
    for r in rules:
        for label in ("title", "remediation", "description"):
            assert_text_is_hedge_free(f"{r.id}.{label}", getattr(r, label))
    live = [r for r in rules if r.applies_to == "live-only"]
    lines = [
        "# Rule catalog",
        "",
        "Generated in the AddOn repository "
        "[saulpatinojr/HCW-NetworkEyes_AddOn](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn) by "
        "`scripts/rules-doc.py`; do not edit by hand. After an engine bump, refresh it from a checkout of the AddOn "
        f"beside the website's: `uv run python scripts/rules-doc.py --out {SITE_PAGE}`.",
        "",
        f"Rules version `{RULES_VERSION}`, topology model `{TOPOLOGY_MODEL_VERSION}`: {len(rules)} rules, "
        f"{len(rules) - len(live)} evaluated over an export, {len(live)} registered as live-only (reported in "
        "`unknowns[]`, never dropped).",
        "",
        _provenance(),
        "",
        "**[VERIFY]** every `Learn` link is the most plausible page on learn.microsoft.com as of 2026-10-10 and awaits "
        "the owner's confirmation. **[VERIFY] [REVIEW REQUIRED]** every framework control reference is a compliance "
        "claim carried over from the Core and awaits legal/compliance review before public exposure.",
        "",
        "## Rules",
        "",
        "| Id | v | Severity | Category | Applies to | Title | Evidence | Learn | Frameworks |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rules:
        frameworks = "; ".join(_fw(m) for m in r.frameworks)
        lines.append(
            f"| {r.id} | {r.version} | {r.severity.value} | {r.category} | {r.applies_to} | {_cell(r.title)} "
            f"| {_cell(r.evidence)} | [{urlsplit(r.learn_url).hostname}]({r.learn_url}) [VERIFY] "
            f"| {_cell(frameworks)} [VERIFY] |"
        )
    lines += ["", "## Texts", ""]
    for r in rules:
        lines += [
            f"### {r.id} {r.title}",
            "",
            r.description,
            "",
            f"Remediation: {r.remediation}",
            "",
            f"Evidence: {r.evidence}. Applies to: {r.applies_to}"
            + ("" if r.needs_properties else " (count-based; works without a properties column)")
            + ".",
            "",
        ]
    return "\n".join(lines)


def _fw(m) -> str:
    control = m.control or (f"{m.control_id} {m.control_name}".strip() if m.control_id or m.control_name else "")
    return f"{m.framework}{': ' + control if control else ''}"


def _cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")


def _arg(flag: str) -> str | None:
    if flag not in sys.argv:
        return None
    i = sys.argv.index(flag)
    if i + 1 >= len(sys.argv) or sys.argv[i + 1].startswith("--"):
        print(f"ERROR: {flag} needs a file name", file=sys.stderr)
        sys.exit(2)
    return sys.argv[i + 1]


def check() -> int:
    """Generate the page twice into a temporary folder: every rule text must be hedge-free (doc() refuses one that is
    not) and the two files must be byte-identical, so the published page depends only on the pinned engine."""
    with tempfile.TemporaryDirectory(prefix="rules-doc-") as tmp:
        first, second = Path(tmp, "first.md"), Path(tmp, "second.md")
        first.write_text(doc() + "\n", encoding="utf-8")
        second.write_text(doc() + "\n", encoding="utf-8")
        a, b = first.read_bytes(), second.read_bytes()
    if a != b:
        print("ERROR: the rule catalog does not generate the same way twice", file=sys.stderr)
        return 1
    lines = a.count(b"\n")
    print(f"rule catalog generates cleanly and deterministically ({lines} lines)")
    return 0


if __name__ == "__main__":
    if "--write" in sys.argv:
        print(
            "ERROR: --write is gone: the catalog is no longer kept in this repository. Write the site page with "
            f"--out {SITE_PAGE}",
            file=sys.stderr,
        )
        sys.exit(2)
    if "--check" in sys.argv:
        sys.exit(check())
    content = doc() + "\n"
    out = _arg("--out")
    if out:
        if not Path(out).parent.is_dir():
            print(
                f"rules-doc: the folder for {out} does not exist; check out the website repository beside this one first",
                file=sys.stderr,
            )
            sys.exit(2)
        Path(out).write_text(content, encoding="utf-8")
        print(f"wrote {out} ({content.count(chr(10))} lines)")
        sys.exit(0)
    print(content, end="")
