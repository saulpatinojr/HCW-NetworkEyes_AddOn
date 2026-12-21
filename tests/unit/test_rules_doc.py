"""scripts/rules-doc.py: the rule catalog page is generated, not kept here (owner decision 2026-12-21).

The page is published on the HCW documentation site (the website repository's docs/addons/networkeyes/rule-catalog.md).
These tests prove the generator runs against the installed engine, that its output depends on nothing but the engine
(two runs are byte-identical), that `--out` and standard output carry the same page, and that the retired `--write`
(which wrote a copy under docs/) is refused rather than recreating that folder.
"""

from __future__ import annotations

import re
import subprocess
import sys

from ..conftest import ROOT

SCRIPT = ROOT / "scripts" / "rules-doc.py"


def _run(*args: str, cwd=ROOT) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, check=False, cwd=cwd)


def test_check_generates_the_page_cleanly_and_deterministically():
    result = _run("--check")
    assert result.returncode == 0, result.stderr
    assert "deterministically" in result.stdout


def test_out_writes_the_same_page_as_standard_output(tmp_path):
    out = tmp_path / "rule-catalog.md"
    written = _run("--out", str(out))
    assert written.returncode == 0, written.stderr
    printed = _run()
    assert printed.returncode == 0, printed.stderr
    page = out.read_text(encoding="utf-8")
    assert page == printed.stdout
    assert page.startswith("# Rule catalog\n")
    assert "scripts/rules-doc.py --out ../HCW-HybridCloudWorks/docs/addons/networkeyes/rule-catalog.md" in page
    assert not re.search(r"<[A-Za-z!/?]", page), "the page is plain Markdown, with no HTML"


def test_write_is_refused_and_creates_nothing(tmp_path):
    result = _run("--write", cwd=tmp_path)
    assert result.returncode == 2 and "--out" in result.stderr
    assert not (ROOT / "docs").exists()


def test_out_without_a_file_name_is_refused():
    result = _run("--out")
    assert result.returncode == 2 and "needs a file name" in result.stderr


def test_out_into_a_missing_folder_is_a_plain_message(tmp_path):
    target = tmp_path / "absent" / "rule-catalog.md"
    run = subprocess.run(
        [sys.executable, str(SCRIPT), "--out", str(target)], capture_output=True, text=True, check=False
    )
    assert run.returncode == 2
    assert "does not exist" in run.stderr
    assert "Traceback" not in run.stderr
    assert not target.exists()
