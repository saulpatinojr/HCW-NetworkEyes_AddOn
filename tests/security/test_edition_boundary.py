"""The lab edition is technically unable to reach Azure (AddOn Integration Standard, section 19)."""

import ast
import csv
import importlib.metadata
import importlib.util
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path, PurePosixPath, PureWindowsPath

import pytest
from packaging.markers import Marker

from ..conftest import ROOT

FORBIDDEN_ENDPOINTS = ("management.azure.com", "login.microsoftonline.com", "graph.microsoft.com")
FORBIDDEN_MODULES = ("azure", "msal", "boto3", "botocore", "msrest", "adal")
FORBIDDEN_SYMBOLS = ("azure.identity", "DefaultAzureCredential", "ClientSecretCredential", "import boto3")
PY_DIRS = [ROOT / "src", ROOT / "scripts"]


def _py_files():
    for base in PY_DIRS:
        yield from (p for p in base.rglob("*.py") if ".venv" not in p.parts)


CLOUD_SDK_PREFIXES = ("azure-", "msal", "msrest", "boto3", "botocore", "adal")
CLOUD_SDK_NAMES = ("azure",)  # the exact distribution name (the old Azure SDK meta-package)
EXTRA_ONLY = re.compile(r"""extra == ['"][A-Za-z0-9][A-Za-z0-9._-]*['"]""")
NO_EXTRA_ENVIRONMENTS = (
    {"sys_platform": "linux", "platform_system": "Linux", "os_name": "posix", "platform_machine": "x86_64"},
    {"sys_platform": "linux", "platform_system": "Linux", "os_name": "posix", "platform_machine": "aarch64"},
    {"sys_platform": "darwin", "platform_system": "Darwin", "os_name": "posix", "platform_machine": "arm64"},
    {"sys_platform": "win32", "platform_system": "Windows", "os_name": "nt", "platform_machine": "AMD64"},
)


def _is_cloud_sdk(name: str) -> bool:
    name = name.lower().replace("_", "-")
    return name in CLOUD_SDK_NAMES or name.startswith(CLOUD_SDK_PREFIXES)


def test_no_cloud_sdk_in_dependency_manifests():
    for name in ("pyproject.toml", "uv.lock"):
        text = (ROOT / name).read_text(encoding="utf-8")
        for pkg in CLOUD_SDK_PREFIXES:
            assert not re.search(rf"^{pkg}[\w-]*==", text, re.MULTILINE), f"{name} pins {pkg}"
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    requested = list(project["project"]["dependencies"])
    for group in project.get("dependency-groups", {}).values():
        requested += [d for d in group if isinstance(d, str)]
    for extra in project["project"].get("optional-dependencies", {}).values():
        requested += list(extra)
    for dep in requested:
        name = re.split(r"[\s\[<>=!~;@]", dep, maxsplit=1)[0]
        assert not _is_cloud_sdk(name), f"pyproject.toml depends on {name}"
        # No extra of any dependency: the engine wheel's [azure] extra is its live discovery.
        assert "[" not in dep.split("@", 1)[0], f"pyproject.toml asks for an extra: {dep}"
    lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    for package in lock["package"]:
        # Everything uv can install is a [[package]] entry.
        assert not _is_cloud_sdk(package["name"]), f"uv.lock locks {package['name']}"
        for table in ("dependencies", "optional-dependencies", "dev-dependencies"):
            entries = package.get(table, [])
            entries = [e for v in entries.values() for e in v] if isinstance(entries, dict) else entries
            for entry in entries:
                assert not _is_cloud_sdk(entry["name"]), f"uv.lock: {package['name']} pulls in {entry['name']}"
        # A dependency's own metadata may name cloud SDKs only behind an extra (the engine wheel's [azure] live
        # discovery), and the checks above prove no extra is requested and nothing of it is locked. The marker must be
        # the extra and nothing else: `extra == 'x' or sys_platform == 'linux'` would install it everywhere on Linux.
        # It is also evaluated for an install that asks for no extra, on every platform this edition runs on.
        for req in package.get("metadata", {}).get("requires-dist", []):
            if _is_cloud_sdk(req["name"]):
                marker = req.get("marker", "")
                where = f"uv.lock: {package['name']} requires {req['name']} ({marker or 'unconditionally'})"
                assert EXTRA_ONLY.fullmatch(marker), where
                for platform in NO_EXTRA_ENVIRONMENTS:
                    assert not Marker(marker).evaluate({**platform, "extra": ""}), where


def test_no_cloud_sdk_imports_anywhere():
    for path in _py_files():
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            for name in names:
                assert name.split(".")[0] not in FORBIDDEN_MODULES, f"{path} imports {name}"


def test_no_azure_endpoints_or_credential_symbols_in_code_or_pane():
    for base in [ROOT / "src", ROOT / "web", ROOT / "scripts"]:
        for path in base.rglob("*"):
            if path.is_file() and path.suffix in {".py", ".js", ".html", ".css", ".json"} and ".venv" not in path.parts:
                text = path.read_text(encoding="utf-8", errors="ignore")
                for endpoint in FORBIDDEN_ENDPOINTS:
                    assert endpoint not in text, f"{path} references {endpoint}"
                for symbol in FORBIDDEN_SYMBOLS:
                    assert symbol not in text, f"{path} references {symbol}"


def _engine_wheel():
    """(import name, distribution, package directory) of the installed engine wheel. The wheel is the only engine
    (ADR-0006), so a missing wheel fails these security tests instead of skipping them."""
    from network_assessment.engine import WHEEL_PACKAGES

    for module, distribution in WHEEL_PACKAGES:
        spec = importlib.util.find_spec(module)
        if spec is not None and spec.submodule_search_locations:
            return module, distribution, Path(next(iter(spec.submodule_search_locations)))
    pytest.fail(f"the engine wheel is not installed (expected one of {WHEEL_PACKAGES})")


# The engine wheel's live discovery, behind its [azure] extra. This edition never imports it (the runtime test below
# proves it), so it is the one part of the engine the import, endpoint and credential scans do not read.
ENGINE_ALLOWED_SUBPACKAGES = ("discovery",)


def _engine_files(suffixes):
    module, _, base = _engine_wheel()
    for path in sorted(base.rglob("*")):
        rel = path.relative_to(base)
        if path.is_file() and path.suffix in suffixes and rel.parts[0] not in ENGINE_ALLOWED_SUBPACKAGES:
            yield path


def test_the_engine_wheel_imports_no_cloud_sdk_outside_its_discovery_extra():
    files = list(_engine_files({".py"}))
    assert files
    for path in files:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            for name in names:
                assert name.split(".")[0] not in FORBIDDEN_MODULES, f"{path} imports {name}"
                assert ".discovery" not in f".{name}", f"{path} imports the discovery extra ({name})"


def test_the_engine_wheel_names_no_azure_endpoint_or_credential_outside_its_discovery_extra():
    for path in _engine_files({".py", ".json", ".txt", ".toml", ".cfg"}):
        text = path.read_text(encoding="utf-8", errors="ignore")
        for needle in FORBIDDEN_ENDPOINTS + FORBIDDEN_SYMBOLS:
            assert needle not in text, f"{path} references {needle}"


def test_the_engine_wheel_installs_only_its_own_package():
    module, distribution, _ = _engine_wheel()
    dist = importlib.metadata.distribution(distribution)
    # The RECORD text itself: `Distribution.files` leaves out entries whose file is missing, which would hide a line
    # pointing outside site-packages.
    record = dist.read_text("RECORD")
    assert record, f"{distribution} has no RECORD"
    paths = [row[0] for row in csv.reader(record.splitlines()) if row]
    assert paths
    allowed = {module, f"{module}-{dist.version}.dist-info"}
    for path in paths:
        parts = path.replace("\\", "/").split("/")
        assert not path.endswith(".pth"), (
            f"{distribution} installs a .pth file ({path}), which runs code at every start"
        )
        # Only the package itself and its own .dist-info directory; no absolute path, no `..` anywhere (a console
        # script or data file outside site-packages would land elsewhere on the system).
        assert not PurePosixPath(path).is_absolute() and not PureWindowsPath(path).is_absolute(), path
        assert ".." not in parts and "" not in parts, f"{distribution} installs {path} outside site-packages"
        assert parts[0] in allowed, f"{distribution} installs {path}; only {sorted(allowed)} are allowed"


def test_an_assessment_through_the_api_loads_no_cloud_sdk_and_no_discovery_module():
    """A fresh interpreter: create the app, run the sample through POST /api/assessments, list what was imported."""
    code = f"""
import json, sys
from fastapi.testclient import TestClient
from network_assessment.app import create_app
from network_assessment.config import Settings
settings = Settings(allow_no_turnstile=True, log_silent=True, site_origins=("https://hybridcloudworks.com",))
with TestClient(create_app(settings, sweep=False)) as client:
    body = open({str(ROOT / "samples" / "sample-resource-graph.json")!r}, "rb").read()
    r = client.post("/api/assessments", content=body, headers={{"content-type": "application/json"}})
    assert r.status_code == 201, r.text
    assert r.json()["summary"]["findingsCount"] > 0
print(json.dumps(sorted(sys.modules)))
"""
    proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=120, cwd=ROOT)
    assert proc.returncode == 0, proc.stderr[-2000:]
    loaded = json.loads(proc.stdout.strip().splitlines()[-1])
    assert "network_assessment.engine" in loaded
    cloud = [m for m in loaded if m.split(".")[0] in FORBIDDEN_MODULES]
    discovery = [m for m in loaded if m.endswith(".discovery") or ".discovery." in m]
    assert cloud == [] and discovery == [], (cloud, discovery)


def test_guard_refuses_identity_endpoint_in_a_fresh_process():
    proc = subprocess.run(
        [sys.executable, "-c", "import network_assessment.app"],
        env={
            "PATH": "/usr/bin:/bin",
            "IDENTITY_ENDPOINT": "http://169.254.169.254/metadata/identity",
            "PYTHONPATH": ":".join(sys.path),
        },
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode != 0


def test_cloud_sdks_not_importable_in_this_environment():
    for module in ("azure", "msal", "boto3"):
        with pytest.raises(ImportError):
            __import__(module)


def test_pane_has_no_credential_inputs():
    for path in (ROOT / "web").glob("*"):
        if path.suffix == ".woff2":
            continue
        text = path.read_text(encoding="utf-8")
        assert 'type="password"' not in text and "type='password'" not in text, path
        assert "<input" not in text or 'type="file"' in text, "the only input is the file picker"
    assert "never asks for credentials" in (ROOT / "web" / "index.html").read_text(encoding="utf-8")


def test_dockerfile_and_compose_have_no_azure():
    """Outside comments, the only `azure` in the Dockerfile is the boundary guard's forbidden list."""
    for name in ("infrastructure/docker/Dockerfile", "docker-compose.yml"):
        for line in (ROOT / name).read_text(encoding="utf-8").splitlines():
            code = line.split("#", 1)[0].lower()
            if "azure" in code or "msal" in code or "boto3" in code:
                assert "forbidden" in code or "edition boundary" in code, f"{name}: {line.strip()}"
            assert "pip install" not in code or "requirements.lock.txt" in code, f"{name}: {line.strip()}"
            assert "identity_endpoint=" not in code and "msi_endpoint=" not in code, f"{name}: {line.strip()}"
            assert "network_mode" not in code and "/var/opt/azcmagent" not in code, f"{name}: {line.strip()}"


def test_health_reports_disabled_by_design(client):
    assert client.get("/api/health").json()["azureConnectivity"] == "disabled-by-design"


def test_coder_template_enforces_adr0032_sandbox_boundary():
    """The na-guided-lab Coder template enforces ADR-0032 / LAB-5 sandbox hardening."""
    tf = (ROOT / "infrastructure" / "coder" / "template" / "main.tf").read_text(encoding="utf-8")
    code_lines = [line.split("#", 1)[0] for line in tf.splitlines()]
    code = "\n".join(code_lines)
    assert 'host = "tcp://coder-docker-proxy:2375"' in code
    assert 'uid            = "65534:65534"' in code
    assert 'home           = "/tmp/home"' in code
    assert 'assessment_dir = "/tmp/home/assessment"' in code
    assert "subdomain       = true" in code
    assert "subdomain = false" not in code
    assert "privileged    = false" in code
    assert 'security_opts = ["no-new-privileges:true"]' in code
    assert 'drop = ["ALL"]' in code
    assert "host_path" not in code
    assert "docker.sock" not in code
    assert "/usr/local/libexec/hcw-boot/hcw-boot network-assessment" in code
    assert "python3 -m zipfile -e" in code
