"""List the image's HIGH and CRITICAL findings that .trivyignore.yaml does not accept; this does not fail the run.

This is the second half of the image scan in `publish-images.yml`. The first half, the gate, fails the run on any HIGH
or CRITICAL finding that has a fixed version, and it does not read `.trivyignore.yaml`. The second half runs Trivy again
with the unfixed findings included and with `.trivyignore.yaml` as its ignore file, and writes a JSON report. This
script reads that report and, for each vulnerability id still in it:

* prints a GitHub `::warning::` line, so the finding shows on the run's page, and
* adds a row to a table in the run's summary (`$GITHUB_STEP_SUMMARY`).

Each one asks the owner to decide: accept it in `.trivyignore.yaml` with a reason, an owner and an expiry date, or act
on it. The script exits 0 and does not fail the run: when the report is missing or cannot be read, or the summary
cannot be written, it says so in a warning instead, because the register pass informs and the gate decides.

Usage: python scripts/report_unaccepted_findings.py REPORT.json   (standard library only)
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

GATED = ("CRITICAL", "HIGH")
REGISTER = ".trivyignore.yaml"


def unaccepted(report: dict) -> list[dict[str, str]]:
    """One row per vulnerability id at HIGH or CRITICAL in the report, worst first, then by id."""
    severity: dict[str, str] = {}
    seen: dict[str, dict[str, set[str]]] = {}
    for result in report.get("Results") or []:
        for vuln in result.get("Vulnerabilities") or []:
            level = str(vuln.get("Severity", "")).upper()
            if level not in GATED:
                continue
            vid = str(vuln.get("VulnerabilityID", "")).strip() or "unknown id"
            if vid not in severity or GATED.index(level) < GATED.index(severity[vid]):
                severity[vid] = level
            fields = seen.setdefault(vid, {"packages": set(), "installed": set(), "fixed": set(), "status": set()})
            fields["packages"].add(str(vuln.get("PkgName") or ""))
            fields["installed"].add(str(vuln.get("InstalledVersion") or ""))
            fields["fixed"].add(str(vuln.get("FixedVersion") or ""))
            fields["status"].add(str(vuln.get("Status") or "unknown"))
    rows = [
        {
            "id": vid,
            "severity": severity[vid],
            **{name: ", ".join(sorted(v for v in values if v)) for name, values in fields.items()},
        }
        for vid, fields in seen.items()
    ]
    for row in rows:
        row["fixed"] = row["fixed"] or "none"
    return sorted(rows, key=lambda r: (GATED.index(r["severity"]), r["id"]))


def _annotation(text: str) -> str:
    """Escape a message for a GitHub workflow command."""
    return text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def _cell(text: str) -> str:
    """Make text safe inside one Markdown table cell: the backslash first, so an existing `\\|` stays escaped."""
    return text.replace("\\", "\\\\").replace("|", "\\|").replace("\r", " ").replace("\n", " ")


def render(rows: list[dict[str, str]]) -> tuple[list[str], list[str]]:
    """(warning lines for the log, Markdown lines for the step summary)."""
    warnings = [
        "::warning title=Image scan register::"
        + _annotation(
            f"{r['id']} ({r['severity']}, {r['packages']} {r['installed']}, fixed version: {r['fixed']}) is not "
            f"accepted in {REGISTER}: decide, then add an entry with a reason, an owner and an expiry date, "
            "or act on it"
        )
        for r in rows
    ]
    summary = ["### Image scan register (findings not accepted in `.trivyignore.yaml`)", ""]
    if not rows:
        summary.append(f"None: every HIGH and CRITICAL finding of this image is accepted in `{REGISTER}`.")
    else:
        summary += [
            f"{len(rows)} HIGH or CRITICAL vulnerability id(s) are not accepted. This does not fail the run; the gate "
            "above already refused any that has a fix.",
            "",
            "| Id | Severity | Packages | Installed | Fixed version | Status |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
        summary += [
            "| "
            + " | ".join(_cell(r[k]) for k in ("id", "severity", "packages", "installed", "fixed", "status"))
            + " |"
            for r in rows
        ]
    return warnings, summary


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("::warning title=Image scan register::usage: report_unaccepted_findings.py REPORT.json")
        return 0
    try:
        report = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
        rows = unaccepted(report)
    except (OSError, ValueError, AttributeError, TypeError) as error:
        print(
            "::warning title=Image scan register::"
            + _annotation(f"the register pass left no readable report ({type(error).__name__}); the gate result stands")
        )
        return 0
    warnings, summary = render(rows)
    for line in warnings:
        print(line)
    print(f"{len(rows)} HIGH or CRITICAL vulnerability id(s) not accepted in {REGISTER}")
    target = os.environ.get("GITHUB_STEP_SUMMARY")
    if target:
        try:
            with open(target, "a", encoding="utf-8") as handle:
                handle.write("\n".join(summary) + "\n")
        except OSError as error:
            print(
                "::warning title=Image scan register::"
                + _annotation(f"could not write the step summary ({type(error).__name__}); the warnings above stand")
            )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
