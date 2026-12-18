"""register-expiry.yml: the weekly reminder before an entry of `.trivyignore.yaml` runs out.

Each entry of the image scan's accepted-risk register has an `expired_at` date; on that date the scanner stops hiding
the finding and tests/security/test_trivyignore_register.py fails on every pull request. The workflow looks 14 days
ahead every Monday and opens one issue (label `image-scan-register`) when an entry is due, never a second one while
one is open, and fails the run when it cannot read the register. The first half of this file checks the workflow text
(triggers, permissions, pins, no `${{ }}` inside a script). The second half runs the step's real `run:` script with
bash and the real yq (mikefarah's, which GitHub's Ubuntu runners ship), with only `date` and `gh` replaced by small
stand-ins on PATH, so the decisions are tested for real without a network or a token. Those tests are skipped only
where bash is missing or the `yq` on PATH is not mikefarah's (`yq --version` does not say so).
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

# Computed from this file's place, not imported from conftest, like the other workflow tests here.
ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "register-expiry.yml"
REGISTER = ROOT / ".trivyignore.yaml"
LABEL = "image-scan-register"
YQ_EXPRESSION = """'.vulnerabilities[] | "\\(.expired_at) \\(.id)"'"""
# The expression the first version used: mikefarah's yq reads an unquoted 2027-01-23 as a timestamp, and adding a
# string to a timestamp fails, so every run went red. A test below proves the real yq still refuses it.
OLD_YQ_EXPRESSION = """'.vulnerabilities[] | .expired_at + " " + .id'"""


def _text() -> str:
    return WORKFLOW.read_text(encoding="utf-8").replace("\r\n", "\n")


def _code(text: str) -> str:
    """The workflow without its comment lines, so a comment can never satisfy (or hide) an assertion."""
    return "\n".join(line for line in text.split("\n") if not line.lstrip().startswith("#"))


def _run_bodies(text: str) -> list[str]:
    """Every `run:` value: a one-line value, or the lines of a block scalar."""
    bodies: list[str] = []
    lines = text.split("\n")
    for index, line in enumerate(lines):
        match = re.match(r"^(\s*)(?:- )?run:\s*(.*)$", line)
        if not match:
            continue
        indent, rest = len(match.group(1)), match.group(2)
        if re.fullmatch(r"[|>][+-]?", rest):
            block = []
            for follower in lines[index + 1 :]:
                if follower.strip() and len(follower) - len(follower.lstrip()) <= indent:
                    break
                block.append(follower)
            bodies.append(textwrap.dedent("\n".join(block)))
        else:
            bodies.append(rest)
    return bodies


# --- the workflow text -------------------------------------------------------------------------------------------


def test_the_workflow_exists():
    assert WORKFLOW.is_file(), "the weekly register reminder .github/workflows/register-expiry.yml is missing"


def test_it_runs_weekly_and_by_hand_only():
    code = _code(_text())
    on = re.search(r"(?ms)^on:\n(.*?)^\S", code)
    assert on, "no `on:` block"
    triggers = re.findall(r"(?m)^  ([a-z_]+):", on.group(1))
    assert triggers == ["schedule", "workflow_dispatch"], triggers
    assert re.findall(r'(?m)^    - cron: "([^"]+)"$', on.group(1)) == ["41 3 * * 1"], "Mondays 03:41 UTC"
    assert re.search(r"(?m)^  workflow_dispatch:\s*$", on.group(1)), "workflow_dispatch takes no inputs"


def test_permissions_are_empty_at_the_top_and_exactly_read_contents_write_issues_on_the_job():
    code = _code(_text())
    assert re.search(r"(?m)^permissions: \{\}$", code), "top-level permissions must be {}"
    jobs = re.findall(r"(?m)^  ([a-z-]+):\n", code.split("\njobs:\n", 1)[1])
    assert jobs == ["remind"], jobs
    job = code.split("\n  remind:\n", 1)[1]
    perms = re.search(r"(?m)^    permissions:\n((?:      .*\n)+)", job)
    assert perms, "the job states its permissions"
    assert sorted(line.strip() for line in perms.group(1).splitlines()) == ["contents: read", "issues: write"]
    assert code.count("permissions:") == 2, "permissions are set in exactly two places"


def test_it_runs_on_the_same_runner_as_its_siblings():
    assert re.findall(r"(?m)^    runs-on: (\S+)$", _code(_text())) == ["ubuntu-26.04"]


def test_every_action_is_pinned_to_a_full_commit_sha():
    uses = re.findall(r"(?m)^\s*(?:- )?uses:\s*(\S+)", _code(_text()))
    assert uses, "the workflow checks out the repository"
    for ref in uses:
        assert re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+@[0-9a-f]{40}", ref), f"{ref} is not pinned by SHA"
    assert "persist-credentials: false" in _code(_text())


def test_no_expression_is_written_into_a_script():
    bodies = _run_bodies(_code(_text()))
    assert len(bodies) == 1, "one script step"
    assert "${{" not in bodies[0], "values reach the script through env:, never as ${{ }} text (template injection)"


def test_the_step_reads_the_register_looks_14_days_ahead_and_checks_for_an_open_issue_first():
    script = _run_bodies(_code(_text()))[0]
    assert "register=.trivyignore.yaml" in script
    assert f"yq -r {YQ_EXPRESSION}" in script
    assert "date -u -d '+14 days' +%F" in script
    assert f"label={LABEL}" in script
    listing = script.index('gh issue list --label "$label" --state open')
    create = script.index("gh issue create")
    assert listing < create, "the open-issue check comes before the create"
    assert script.count("gh issue create") == 1


# --- the script, run for real ------------------------------------------------------------------------------------


def _find_bash() -> str | None:
    if sys.platform == "win32":
        for candidate in (r"C:\Program Files\Git\bin\bash.exe", r"C:\Program Files\Git\usr\bin\bash.exe"):
            if Path(candidate).is_file():
                return candidate
        return None
    return shutil.which("bash")


BASH = _find_bash()


def _mikefarah_yq() -> str | None:
    """The `yq` on PATH when it is mikefarah's (the one on GitHub's runners), else None."""
    found = shutil.which("yq")
    if found is None:
        return None
    try:
        version = subprocess.run([found, "--version"], capture_output=True, text=True, timeout=30, check=False)
    except OSError:
        return None
    return found if "mikefarah" in version.stdout + version.stderr else None


YQ = _mikefarah_yq()
needs_tools = pytest.mark.skipif(
    BASH is None or YQ is None, reason="bash and mikefarah's yq (both on GitHub's Ubuntu runners) are needed"
)
DATE_STUB = """\
[ "$*" = "-u -d +14 days +%F" ] || { echo "unexpected date call: $*" >&2; exit 2; }
echo "$FAKE_LIMIT"
"""
GH_STUB = """\
echo "$*" >> "$STUB_DIR/gh.log"
case "$1 $2" in
  "label create") exit 0 ;;
  "issue list")
    case "$*" in
      *"--jq length"*) echo "$OPEN_ISSUES" ;;
      *) echo 42 ;;
    esac ;;
  "issue create")
    while [ $# -gt 0 ]; do [ "$1" = "--body-file" ] && cp "$2" "$STUB_DIR/body.md"; shift; done ;;
  *) echo "unexpected gh call" >&2; exit 2 ;;
esac
"""

ENTRY = """\
  - id: {id}
    statement: >-
      a reason long enough for the register test, which this stand-in does not read at all here
    owner: saulpatinojr
    expired_at: {day}
"""


def _register(*entries: tuple[str, str]) -> str:
    return "vulnerabilities:\n" + "".join(ENTRY.format(id=i, day=d) for i, d in entries)


def _run(
    tmp_path: Path, register: str | None, limit: str = "2027-01-10", open_issues: str = "0", script: str | None = None
):
    """Run the step in a folder holding `register` as `.trivyignore.yaml` (or no file when None). Returns the exit
    code, what it printed, the gh calls and the issue body (empty when no issue was made)."""
    work = tmp_path / "repo"
    stubs = tmp_path / "stubs"
    bin_dir = tmp_path / "bin"
    for folder in (work, stubs, bin_dir):
        folder.mkdir()
    if register is not None:
        (work / ".trivyignore.yaml").write_text(register, encoding="utf-8", newline="\n")
    for name, body in (("date", DATE_STUB), ("gh", GH_STUB)):
        (bin_dir / name).write_text("#!/usr/bin/env bash\n" + body, encoding="utf-8", newline="\n")
    for stub in bin_dir.iterdir():
        stub.chmod(0o755)
    step = tmp_path / "step.sh"
    step.write_text(script or _run_bodies(_code(_text()))[0], encoding="utf-8", newline="\n")
    assert YQ is not None
    env = {
        # The stand-ins come first; the real yq's folder next, so the script runs the yq GitHub's runner has.
        "PATH": f"{bin_dir.as_posix()}:{Path(YQ).parent.as_posix()}:/usr/bin:/bin",
        "GH_REPO": "example/repository",
        "GH_TOKEN": "not-a-token",
        "STUB_DIR": stubs.as_posix(),
        "FAKE_LIMIT": limit,
        "OPEN_ISSUES": open_issues,
        "TMPDIR": tmp_path.as_posix(),
    }
    assert BASH is not None
    result = subprocess.run(
        [BASH, "-e", step.as_posix()], cwd=work, env=env, capture_output=True, text=True, timeout=60
    )
    log = stubs / "gh.log"
    body = stubs / "body.md"
    calls = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
    return (
        result.returncode,
        result.stdout + result.stderr,
        calls,
        body.read_text(encoding="utf-8") if body.exists() else "",
    )


def _creates(calls: list[str]) -> list[str]:
    return [call for call in calls if call.startswith("issue create")]


@needs_tools
def test_the_real_register_is_read_and_nothing_is_due_well_before_its_dates(tmp_path):
    code, out, calls, _ = _run(tmp_path, REGISTER.read_text(encoding="utf-8"), limit="2026-01-01")
    assert code == 0, out
    assert calls == [] and "No entry is due by 2026-01-01" in out, out


@needs_tools
def test_nothing_due_exits_zero_and_makes_no_issue(tmp_path):
    code, out, calls, _ = _run(tmp_path, _register(("CVE-2099-1", "2027-03-01"), ("CVE-2099-2", "2027-02-01")))
    assert code == 0, out
    assert calls == [], "no gh call at all when nothing is due"
    assert "The earliest review date is 2027-02-01." in out


@needs_tools
def test_one_entry_due_makes_exactly_one_issue_naming_it(tmp_path):
    code, out, calls, body = _run(tmp_path, _register(("CVE-2099-1", "2027-03-01"), ("CVE-2099-2", "2027-01-10")))
    assert code == 0, out
    creates = _creates(calls)
    assert len(creates) == 1, calls
    assert f"--label {LABEL}" in creates[0]
    assert "--title Image scan register: entries due for review by 2027-01-10" in creates[0]
    assert any(call.startswith(f"label create {LABEL}") for call in calls)
    assert "`CVE-2099-2`, review date 2027-01-10" in body and "CVE-2099-1" not in body
    assert "https://github.com/example/repository/blob/main/.trivyignore.yaml" in body
    assert body.rstrip().endswith("---\n_Opened by the weekly register-expiry workflow._"), body


@needs_tools
def test_an_entry_already_past_its_date_is_due(tmp_path):
    code, out, calls, body = _run(tmp_path, _register(("CVE-2099-3", "2026-06-01")))
    assert code == 0, out
    assert len(_creates(calls)) == 1 and "`CVE-2099-3`, review date 2026-06-01" in body


@needs_tools
def test_an_open_issue_means_no_second_one(tmp_path):
    code, out, calls, _ = _run(tmp_path, _register(("CVE-2099-1", "2027-01-01")), open_issues="1")
    assert code == 0, out
    assert _creates(calls) == [], calls
    assert "Issue #42 is already open" in out


@needs_tools
@pytest.mark.parametrize(
    "register, why",
    [
        (None, "missing"),
        ("vulnerabilities: []\n", "lists no entries"),
        ("# nothing here\n", "lists no entries"),
        ("vulnerabilities: [\n", "could not read"),
        (_register(("CVE-2099-1", "soon")), "no readable expired_at date"),
        ("vulnerabilities:\n  - statement: no id here\n    expired_at: 2027-01-01\n", "no readable expired_at date"),
        ("vulnerabilities:\n  - id: CVE-2099-1\n    statement: no date here\n", "no readable expired_at date"),
        (_register(("not-an-advisory", "2027-01-01")), "or id (CVE- or GHSA-)"),
        (_register(('"CVE-2099-1 and more"', "2027-01-01")), "or id (CVE- or GHSA-)"),
        (_register(('"[link](https://example.com)"', "2027-01-01")), "or id (CVE- or GHSA-)"),
    ],
    ids=[
        "missing-file",
        "empty-register",
        "no-vulnerabilities-key",
        "not-yaml",
        "bad-date",
        "no-id",
        "no-date",
        "id-not-an-advisory",
        "id-with-a-space",
        "id-with-markdown",
    ],
)
def test_a_register_that_cannot_be_read_fails_the_run(tmp_path, register, why):
    code, out, calls, _ = _run(tmp_path, register)
    assert code != 0, out
    assert why in out and "::error::" in out, out
    assert _creates(calls) == []


@needs_tools
def test_an_unreadable_open_issue_count_fails_rather_than_opening_another(tmp_path):
    code, out, calls, _ = _run(tmp_path, _register(("CVE-2099-1", "2027-01-01")), open_issues="")
    assert code != 0, out
    assert _creates(calls) == []


@needs_tools
def test_a_ghsa_id_and_a_quoted_date_are_read(tmp_path):
    code, out, calls, body = _run(tmp_path, _register(("GHSA-abcd-1234-wxyz", '"2027-01-02"')))
    assert code == 0, out
    assert len(_creates(calls)) == 1 and "`GHSA-abcd-1234-wxyz`, review date 2027-01-02" in body


@needs_tools
def test_the_issue_says_how_it_is_closed(tmp_path):
    _, out, _, body = _run(tmp_path, _register(("CVE-2099-1", "2027-01-01")))
    assert (
        "Close this issue in the pull request that removes the entries or moves their dates; while it stays open, "
        "the next reminder is not opened." in body
    ), out


@needs_tools
def test_the_old_expression_fails_with_the_real_yq(tmp_path):
    """Proves these tests run the real yq: the `+` form the first version used fails on the real register."""
    script = _run_bodies(_code(_text()))[0]
    assert f"yq -r {YQ_EXPRESSION}" in script
    code, out, calls, _ = _run(
        tmp_path,
        REGISTER.read_text(encoding="utf-8"),
        limit="2026-01-01",
        script=script.replace(YQ_EXPRESSION, OLD_YQ_EXPRESSION),
    )
    assert code != 0 and "yq could not read" in out, out
    assert _creates(calls) == []
