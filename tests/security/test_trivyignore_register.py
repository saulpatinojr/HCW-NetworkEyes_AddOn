"""The image scan's accepted-risk register `.trivyignore.yaml` and the two scans in publish-images.yml, as tests.

The lab image is scanned twice before anything is published. The gate fails the run on any HIGH or CRITICAL finding
that has a fixed version, and it must never read the register, so no entry can hide a finding that has a fix. The
register pass runs after it, includes the findings that have no fix yet, leaves out the ones `.trivyignore.yaml`
accepts, and turns the rest into warnings and a summary table without failing the run
(`scripts/report_unaccepted_findings.py`).

Three things are checked here. Every entry of the register has an id, a reason a stranger can check, an owner and an
expiry date no more than 180 days ahead, and none is past its expiry (a stale decision turns this test red on every pull
request until someone reads the entry again). The workflow keeps the gate as it is and runs the register pass after it,
with the register. The report script lists what it should and does not fail the run. These are static checks of the
files and unit tests of the script; they do not prove how Trivy or GitHub behave (the scans that do are in
VALIDATION.md). The register format and its rules are the ones the Cloud Crawler appliance uses
(saulpatinojr/HCW-CloudCrawler_App, tests/unit/test_image_scan.py).
"""

from __future__ import annotations

import importlib.util
import json
import re
from datetime import date, timedelta
from pathlib import Path

import pytest

# Computed from this file's place, not imported from conftest, like the other workflow tests here.
ROOT = Path(__file__).resolve().parents[2]
REGISTER = ROOT / ".trivyignore.yaml"
WORKFLOW = ROOT / ".github" / "workflows" / "publish-images.yml"
SCRIPT = ROOT / "scripts" / "report_unaccepted_findings.py"
MAX_DAYS_AHEAD = 180
MIN_STATEMENT_WORDS = 12
REQUIRED = ("id", "statement", "owner", "expired_at")
OPTIONAL = ("paths", "purls")
OWNER_NAME = "saulpatinojr"
VULN_ID = re.compile(r"^(CVE-\d{4}-\d{4,}|GHSA(-[23456789cfghjmpqrvwx]{4}){3}|DSA-\d+-\d+|DLA-\d+-\d+)$")
OWNER = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")
TRIVY_ACTION = "aquasecurity/trivy-action@"


def parse_register(text: str) -> list[dict[str, str]]:
    """Read the register: a `vulnerabilities:` list of flat entries; scalars are plain, quoted or `>-` folded blocks.

    The format is deliberately narrow (the tests use no YAML library). A line that does not fit is an error, so the
    file cannot drift into a shape this test does not understand."""
    entries: list[dict[str, str]] = []
    key = ""
    block = False
    seen_root = False
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line == "vulnerabilities: []":
            return []
        if line == "vulnerabilities:":
            seen_root = True
            continue
        if not seen_root:
            raise ValueError(f"line {number}: expected 'vulnerabilities:' first: {line!r}")
        start = re.fullmatch(r"  - (\w+): ?(.*)", line)
        field = re.fullmatch(r"    (\w+): ?(.*)", line)
        if start or field:
            match = start or field
            assert match is not None
            if start:
                entries.append({})
            if not entries:
                raise ValueError(f"line {number}: a field before the first '- ' entry")
            key, value = match.group(1), match.group(2).strip()
            if key in entries[-1]:
                raise ValueError(f"line {number}: {key} appears twice in one entry")
            block = value in (">-", ">", "|", "|-")
            entries[-1][key] = "" if block else value.strip("\"'")
        elif block and line.startswith("      "):
            entries[-1][key] = f"{entries[-1][key]} {line.strip()}".strip()
        else:
            raise ValueError(f"line {number}: not an entry, a field or a folded line: {line!r}")
    if not seen_root:
        raise ValueError("no 'vulnerabilities:' list")
    return entries


def problems(entries: list[dict[str, str]], today: date) -> list[str]:
    """Every way an accepted-risk entry is not acceptable; an empty list means the register is sound."""
    found: list[str] = []
    ids: list[str] = []
    for position, entry in enumerate(entries, start=1):
        label = entry.get("id") or f"entry {position}"
        for name in REQUIRED:
            if not entry.get(name, "").strip():
                found.append(f"{label}: no {name}")
        for name in entry:
            if name not in REQUIRED + OPTIONAL:
                found.append(f"{label}: unknown field {name}")
        if entry.get("id") and not VULN_ID.fullmatch(entry["id"]):
            found.append(f"{label}: id is not a CVE, GHSA, DSA or DLA identifier")
        if entry.get("id"):
            ids.append(entry["id"])
        if entry.get("statement") and len(entry["statement"].split()) < MIN_STATEMENT_WORDS:
            found.append(f"{label}: the reason is too short to be checked by a stranger")
        if entry.get("owner"):
            if not OWNER.fullmatch(entry["owner"]):
                found.append(f"{label}: owner is not a GitHub user name")
            elif entry["owner"] != OWNER_NAME:
                found.append(f"{label}: owner is not {OWNER_NAME}, who answers for this repository")
        raw = entry.get("expired_at", "").strip()
        if raw:
            try:
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
                    raise ValueError(raw)
                expiry = date.fromisoformat(raw)
            except ValueError:
                found.append(f"{label}: expired_at {raw!r} is not a YYYY-MM-DD date")
            else:
                if expiry <= today:
                    found.append(f"{label}: expired on {expiry}; re-read the entry and renew or remove it")
                elif expiry > today + timedelta(days=MAX_DAYS_AHEAD):
                    found.append(f"{label}: expires {expiry}, more than {MAX_DAYS_AHEAD} days ahead")
    found.extend(f"{name}: listed more than once" for name in sorted({i for i in ids if ids.count(i) > 1}))
    return found


GOOD = {
    "id": "CVE-2026-0001",
    "statement": "the flawed tool is installed but nothing in the lab edition runs it and the container has no shell",
    "owner": "saulpatinojr",
    "expired_at": "2027-01-23",
}
TODAY = date(2026, 12, 18)


# --- the register ------------------------------------------------------------------------------------------------


def test_the_register_is_sound_today():
    entries = parse_register(REGISTER.read_text(encoding="utf-8"))
    assert entries, "the register lists the accepted findings; an empty one is written `vulnerabilities: []`"
    assert problems(entries, date.today()) == []


def test_a_sound_entry_passes():
    assert problems([dict(GOOD)], TODAY) == []


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ({"statement": ""}, "no statement"),
        ({"statement": "not reachable from the app"}, "reason is too short"),
        ({"owner": ""}, "no owner"),
        ({"owner": "two words"}, "not a GitHub user name"),
        ({"owner": "someone-else"}, "owner is not saulpatinojr"),
        ({"expired_at": ""}, "no expired_at"),
        ({"expired_at": "next quarter"}, "not a YYYY-MM-DD date"),
        ({"expired_at": "2027-1-23"}, "not a YYYY-MM-DD date"),
        ({"expired_at": "2026-12-18"}, "expired on 2026-12-18"),
        ({"expired_at": "2026-01-01"}, "expired on 2026-01-01"),
        ({"expired_at": "2027-06-17"}, "more than 180 days ahead"),
        ({"id": "fake finding"}, "not a CVE, GHSA, DSA or DLA identifier"),
        ({"id": ""}, "no id"),
        ({"reason": "an extra field"}, "unknown field reason"),
    ],
)
def test_each_way_an_entry_can_be_wrong_is_reported(change, expected):
    entry = {**GOOD, **change}
    assert any(expected in line for line in problems([entry], TODAY)), problems([entry], TODAY)


def test_the_last_allowed_day_is_exactly_180_days_ahead():
    assert problems([{**GOOD, "expired_at": "2027-06-16"}], TODAY) == []


def test_an_entry_missing_its_review_date_altogether_is_reported():
    entry = {k: v for k, v in GOOD.items() if k != "expired_at"}
    assert problems([entry], TODAY) == [f"{GOOD['id']}: no expired_at"]


def test_a_duplicate_id_is_reported():
    assert "CVE-2026-0001: listed more than once" in problems([dict(GOOD), dict(GOOD)], TODAY)


def test_the_parser_reads_quoted_plain_and_folded_values():
    text = (
        "# comment\nvulnerabilities:\n  - id: CVE-2026-0001\n    statement: >-\n      first part\n      second part\n"
        '    owner: "someone"\n    expired_at: 2027-01-23\n'
    )
    assert parse_register(text) == [
        {"id": "CVE-2026-0001", "statement": "first part second part", "owner": "someone", "expired_at": "2027-01-23"}
    ]


@pytest.mark.parametrize(
    "text",
    [
        "- id: CVE-2026-0001\n",
        "vulnerabilities:\n    id: CVE-2026-0001\n",
        "vulnerabilities:\n  - id: CVE-2026-0001\n    id: CVE-2026-0002\n",
        "vulnerabilities:\n  - id: CVE-2026-0001\n  stray: line\n",
        "misconfigurations:\n  - id: AVD-1\n",
    ],
)
def test_a_register_the_parser_cannot_read_is_an_error_not_a_pass(text):
    with pytest.raises(ValueError):
        parse_register(text)


def test_an_empty_register_is_allowed():
    assert parse_register("vulnerabilities: []\n") == []


def test_no_plain_trivyignore_or_trivy_config_file_exists_that_the_gate_would_read_by_itself():
    """Trivy reads `.trivyignore` and its config file `trivy.yaml` from the working folder when none is named. The gate
    names neither, so such a file at the root would quietly reach the gate and could hide a finding that has a fix."""
    for name in (".trivyignore", "trivy.yaml", "trivy.yml"):
        assert not (ROOT / name).exists(), f"{name} at the root would be read by the gate"


# --- the workflow ------------------------------------------------------------------------------------------------


def _steps() -> list[str]:
    """The text of each step of the build-scan-publish job, in order."""
    body = WORKFLOW.read_text(encoding="utf-8")
    job = body.split("\n  build-scan-publish:\n", 1)[1]
    job = "\n".join(line for line in job.splitlines() if not line.lstrip().startswith("#"))  # comments are not steps
    return [chunk for chunk in re.split(r"(?m)^(?=      - )", job) if chunk.startswith("      - ")]


def _index(steps: list[str], marker: str) -> int:
    found = [i for i, step in enumerate(steps) if marker in step]
    assert len(found) == 1, f"expected exactly one step containing {marker!r}, found {len(found)}"
    return found[0]


def _uses(step: str) -> str:
    match = re.search(r"uses: (\S+)", step)
    assert match, step
    return match.group(1)


def test_the_gate_still_fails_on_fixable_high_and_critical_and_never_reads_the_register():
    steps = _steps()
    gate = steps[_index(steps, "name: Scan before publishing")]
    assert _uses(gate).startswith(TRIVY_ACTION)
    assert re.search(r"[A-Za-z0-9@/._-]+@[0-9a-f]{40} #", gate), "the Trivy action stays pinned by commit SHA"
    for setting in ('exit-code: "1"', 'severity: "HIGH,CRITICAL"', "ignore-unfixed: true"):
        assert setting in gate, f"the gate lost {setting}"
    for forbidden in (
        "trivyignores",
        "ignorefile",
        "IGNOREFILE",
        ".trivyignore",
        "continue-on-error",
        "if:",
        "cache-dir",
    ):
        assert forbidden not in gate, f"the gate must not have {forbidden}"


TRIVY_FLOOR = (0, 72, 0)  # the plugin path-traversal fix, GHSA-69fq-xp46-6x23
TRIVY_VERSION = re.compile(r'version: "v(\d+)\.(\d+)\.(\d+)"')


def _trivy_steps() -> list[tuple[str, str]]:
    """(workflow file name, step text) for every step in any workflow that uses the Trivy action."""
    found = []
    for path in sorted((ROOT / ".github" / "workflows").glob("*.y*ml")):
        code = "\n".join(
            line for line in path.read_text(encoding="utf-8").splitlines() if not line.lstrip().startswith("#")
        )
        for step in re.split(r"(?m)^(?=\s+- )", code):
            if re.search(r"(?m)^\s+(?:- )?uses: " + re.escape(TRIVY_ACTION), step):
                found.append((path.name, step))
    return found


def trivy_version_problems(steps: list[tuple[str, str]]) -> list[str]:
    """Each step that installs Trivy must pin a version of 0.72.0 or later; a step that skips setup reuses the binary
    an earlier step installed and must not name a version of its own (the action would ignore it)."""
    problems = []
    for name, step in steps:
        versions = TRIVY_VERSION.findall(step)
        if "skip-setup-trivy: true" in step:
            if versions:
                problems.append(f"{name}: a step that skips setup names a version it would not install")
            continue
        if len(versions) != 1:
            problems.append(f"{name}: a Trivy step does not pin the Trivy version (the action alone installs v0.70.0)")
        elif tuple(int(part) for part in versions[0]) < TRIVY_FLOOR:
            problems.append(f"{name}: Trivy v{'.'.join(versions[0])} is older than 0.72.0 (GHSA-69fq-xp46-6x23)")
    return problems


def test_every_trivy_step_that_installs_trivy_pins_0_72_0_or_later():
    steps = _trivy_steps()
    assert {name for name, _ in steps} >= {"publish-images.yml", "iac-validate.yml"}, steps
    assert trivy_version_problems(steps) == []


def test_the_gate_installs_the_pinned_trivy_and_the_register_pass_reuses_it():
    steps = _steps()
    gate = steps[_index(steps, "name: Scan before publishing")]
    assert 'version: "v' in gate and "skip-setup-trivy" not in gate, "the gate is the step that installs Trivy"


@pytest.mark.parametrize(
    "step, expected",
    [
        ("- uses: aquasecurity/trivy-action@x\n  with: { image-ref: i }", "does not pin"),
        ('- uses: aquasecurity/trivy-action@x\n  with: { version: "v0.70.0" }', "older than 0.72.0"),
        ('- uses: aquasecurity/trivy-action@x\n  with: { version: "v0.71.9" }', "older than 0.72.0"),
        (
            '- uses: aquasecurity/trivy-action@x\n  with: { skip-setup-trivy: true, version: "v0.76.1" }',
            "would not install",
        ),
    ],
    ids=["no-version", "action-default", "just-below", "version-on-a-skipped-setup"],
)
def test_each_way_the_trivy_version_can_be_wrong_is_reported(step, expected):
    problems = trivy_version_problems([("example.yml", step)])
    assert len(problems) == 1 and expected in problems[0], problems


def test_the_floor_itself_and_newer_versions_pass():
    for version in ("v0.72.0", "v0.76.1", "v1.0.0"):
        assert (
            trivy_version_problems(
                [("e.yml", f'- uses: aquasecurity/trivy-action@x\n  with: {{ version: "{version}" }}')]
            )
            == []
        )


def test_no_trivy_setting_is_given_to_the_whole_workflow_or_job():
    """A TRIVY_ variable at workflow or job level would reach the gate too (TRIVY_SKIP_DB_UPDATE there would let the
    gate scan with an old database). Such settings belong on the register pass only."""
    body = WORKFLOW.read_text(encoding="utf-8")
    top = re.search(r"(?ms)^env:\n(.*?)^\S", body)
    job = re.search(r"(?ms)^  build-scan-publish:\n(.*?)^    steps:", body)
    assert job, "the build-scan-publish job is missing"
    for where, text in (("workflow", top.group(1) if top else ""), ("job", job.group(1))):
        assert "TRIVY_" not in text, f"a TRIVY_ setting at {where} level reaches both scans"


def test_the_register_pass_runs_after_the_gate_with_the_register_and_never_fails():
    steps = _steps()
    gate = _index(steps, "name: Scan before publishing")
    register = _index(steps, "trivyignores:")
    assert register > gate, "the register pass runs after the gate"
    step = steps[register]
    assert _uses(step) == _uses(steps[gate]), "the register pass uses the same pinned Trivy action as the gate"
    for setting in (
        "trivyignores: .trivyignore.yaml",
        'exit-code: "0"',
        'severity: "HIGH,CRITICAL"',
        "ignore-unfixed: false",
        "skip-setup-trivy: true",
        "format: json",
        'output: "${{ runner.temp }}/trivy-register.json"',
        'cache: "false"',
        'TRIVY_SKIP_DB_UPDATE: "true"',
        'TRIVY_SKIP_JAVA_DB_UPDATE: "true"',
        "continue-on-error: true",
    ):
        assert setting in step, f"the register pass lost {setting}"
    assert "cache-dir" not in step, "both scans use the default cache folder, so the register pass reads the gate's DB"
    assert 'image-ref: "${{ env.IMAGE }}:scan"' in step and 'image-ref: "${{ env.IMAGE }}:scan"' in steps[gate]


def test_the_report_step_reads_the_register_pass_and_both_come_before_the_push():
    steps = _steps()
    register = _index(steps, "trivyignores:")
    report = _index(steps, "scripts/report_unaccepted_findings.py")
    publish = _index(steps, "id: gate")
    assert register < report < publish, "gate, register pass, report, then the publishing decision"
    assert 'REPORT: "${{ runner.temp }}/trivy-register.json"' in steps[report]
    assert 'python scripts/report_unaccepted_findings.py "$REPORT"' in steps[report]
    conditions = re.findall(r"(?m)^\s+(?:- )?if: (.*)$", steps[report])
    assert conditions == ["always()"], "the report step runs even when the register pass breaks (if: always())"
    body = WORKFLOW.read_text(encoding="utf-8")
    assert "TRIVY_IGNOREFILE" not in body, "the register is passed to the register pass only, through trivyignores"
    assert body.count(".trivyignore.yaml") >= 1 and body.count("trivyignores:") == 1


# --- the report script -------------------------------------------------------------------------------------------


def _script():
    spec = importlib.util.spec_from_file_location("report_unaccepted_findings", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


REPORT = {
    "Results": [
        {
            "Target": "image (debian 13.8)",
            "Vulnerabilities": [
                {
                    "VulnerabilityID": "CVE-2026-0002",
                    "PkgName": "libexample1",
                    "InstalledVersion": "1.0-1",
                    "Severity": "HIGH",
                    "Status": "affected",
                },
                {
                    "VulnerabilityID": "CVE-2026-0002",
                    "PkgName": "example-bin",
                    "InstalledVersion": "1.0-1",
                    "Severity": "HIGH",
                    "Status": "affected",
                },
                {
                    "VulnerabilityID": "CVE-2026-0003",
                    "PkgName": "libother0",
                    "InstalledVersion": "2.0-1",
                    "FixedVersion": "2.0-2",
                    "Severity": "CRITICAL",
                    "Status": "fixed",
                },
                {"VulnerabilityID": "CVE-2026-0004", "PkgName": "x", "Severity": "MEDIUM"},
            ],
        },
        {"Target": "Python", "Vulnerabilities": None},
    ]
}


def test_the_report_lists_each_unaccepted_id_once_worst_first_and_skips_lower_severities():
    rows = _script().unaccepted(REPORT)
    assert [r["id"] for r in rows] == ["CVE-2026-0003", "CVE-2026-0002"]
    assert rows[1]["packages"] == "example-bin, libexample1" and rows[1]["fixed"] == "none"
    assert rows[0]["fixed"] == "2.0-2"


def test_the_report_writes_one_warning_per_id_and_a_summary_table_and_exits_zero(tmp_path, monkeypatch, capsys):
    report = tmp_path / "report.json"
    report.write_text(json.dumps(REPORT), encoding="utf-8")
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    assert _script().main(["report", str(report)]) == 0
    out = capsys.readouterr().out
    assert out.count("::warning title=Image scan register::") == 2
    table = summary.read_text(encoding="utf-8")
    assert "| CVE-2026-0002 | HIGH | example-bin, libexample1 | 1.0-1 | none | affected |" in table


def test_an_empty_report_says_everything_is_accepted(tmp_path, monkeypatch, capsys):
    report = tmp_path / "report.json"
    report.write_text(json.dumps({"Results": []}), encoding="utf-8")
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    assert _script().main(["report", str(report)]) == 0
    assert "::warning" not in capsys.readouterr().out
    assert "None: every HIGH and CRITICAL finding" in summary.read_text(encoding="utf-8")


@pytest.mark.parametrize("content", [None, "not json", "[]"])
def test_a_missing_or_unreadable_report_is_a_warning_never_a_failure(tmp_path, monkeypatch, capsys, content):
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    report = tmp_path / "report.json"
    if content is not None:
        report.write_text(content, encoding="utf-8")
    assert _script().main(["report", str(report)]) == 0
    assert "no readable report" in capsys.readouterr().out


def test_a_summary_that_cannot_be_written_is_a_warning_not_a_failure(tmp_path, monkeypatch, capsys):
    report = tmp_path / "report.json"
    report.write_text(json.dumps(REPORT), encoding="utf-8")
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "no-such-folder" / "summary.md"))
    assert _script().main(["report", str(report)]) == 0
    assert "could not write the step summary (FileNotFoundError)" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("a|b", "a\\|b"),
        ("a\\|b", "a\\\\\\|b"),
        ("a\r\nb", "a  b"),
        ("a\rb", "a b"),
    ],
)
def test_a_table_cell_cannot_break_its_row(text, expected):
    assert _script()._cell(text) == expected


def test_a_message_cannot_break_out_of_its_workflow_command():
    rows = [{"id": "CVE-2026-0005", "severity": "HIGH", "packages": "a%b\nc", "installed": "1", "fixed": "none"}]
    warnings, _ = _script().render([{**rows[0], "status": "affected"}])
    assert "\n" not in warnings[0] and "a%25b%0Ac" in warnings[0]
