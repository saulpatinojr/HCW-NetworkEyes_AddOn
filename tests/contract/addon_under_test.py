"""What the shared contract test (test_addon_contract.py) needs to know about this add-on. This file is its own."""

import json

from network_assessment import ADDON_ID
from network_assessment.app import create_app
from network_assessment.config import TURNSTILE_ACTION
from network_assessment.edition import EditionBoundaryError, assert_lab_cannot_reach_azure
from network_assessment.routes import assessments

from ..conftest import ROOT, make_settings

UPLOAD_PATH = "/api/assessments"
ID_FIELD = "assessmentId"
# Where the slow part of an upload is called from, so the test can hold it still and see what else keeps working.
EVALUATION = (assessments, "assess")
PANE_FILES = (ROOT / "web" / "index.html", ROOT / "web" / "app.js")


def upload_body(rows: int = 1) -> bytes:
    """A small upload this add-on accepts. Its text holds the marker the log test looks for."""
    return json.dumps(
        [{"name": f"visitor-secret-{i}", "type": "microsoft.network/virtualnetworks"} for i in range(rows)]
    ).encode()


__all__ = [
    "ADDON_ID",
    "EVALUATION",
    "ID_FIELD",
    "PANE_FILES",
    "ROOT",
    "TURNSTILE_ACTION",
    "UPLOAD_PATH",
    "EditionBoundaryError",
    "assert_lab_cannot_reach_azure",
    "create_app",
    "make_settings",
    "upload_body",
]
