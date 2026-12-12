"""Isolated execution: replay a request or run the test suite against a copy of the app.

Every call runs in a separate Python process, so a crashing app never affects ProofOps.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

_REPLAY = r'''
import json, sys, traceback
from fastapi.testclient import TestClient
from demo_app.app import app
req = json.loads(sys.argv[1])
out = {}
try:
    r = TestClient(app).request(req["method"], req["path"], json=req.get("json"))
    out = {"status": r.status_code, "body": r.text[:500], "error_type": None}
except Exception as e:
    out = {"status": 500, "error_type": type(e).__name__, "error": str(e),
           "traceback": traceback.format_exc()[-2500:]}
print("__RESULT__" + json.dumps(out))
'''


def replay(app_root: Path, request: dict, timeout: int = 60) -> dict:
    """Send one request to the app whose package lives in app_root/demo_app."""
    p = subprocess.run([sys.executable, "-c", _REPLAY, json.dumps(request)], cwd=app_root,
                       capture_output=True, text=True, timeout=timeout,
                       env={"PYTHONPATH": str(app_root), "PATH": "/usr/bin:/bin"})
    for line in p.stdout.splitlines():
        if line.startswith("__RESULT__"):
            return json.loads(line[len("__RESULT__"):])
    return {"status": None, "error_type": "SandboxError", "error": (p.stderr or p.stdout)[-800:]}


def run_tests(app_root: Path, timeout: int = 180) -> dict:
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "demo_app/tests"],
                       cwd=app_root, capture_output=True, text=True, timeout=timeout,
                       env={"PYTHONPATH": str(app_root), "PATH": "/usr/bin:/bin"})
    tail = p.stdout.strip().splitlines()[-1] if p.stdout.strip() else ""
    passed = int(m.group(1)) if (m := re.search(r"(\d+) passed", tail)) else 0
    failed = int(m.group(1)) if (m := re.search(r"(\d+) failed", tail)) else 0
    errors = int(m.group(1)) if (m := re.search(r"(\d+) error", tail)) else 0
    failing = re.findall(r"^FAILED (\S+)", p.stdout, re.M)
    return {"passed": passed, "failed": failed + errors, "total": passed + failed + errors,
            "ok": p.returncode == 0 and passed > 0, "failing": failing, "summary": tail}


class Sandbox:
    """A throw-away copy of the live app. External services are healthy here by design."""

    def __init__(self, live_app: Path):
        self.root = Path(tempfile.mkdtemp(prefix="proofops-sbx-"))
        shutil.copytree(live_app, self.root / "demo_app",
                        ignore=shutil.ignore_patterns("env_state.json", "__pycache__", "bugs"))

    @property
    def app(self) -> Path:
        return self.root / "demo_app"

    def write(self, rel: str, content: str) -> None:
        (self.app / rel).write_text(content)

    def read(self, rel: str) -> str:
        return (self.app / rel).read_text()

    def replay(self, request: dict) -> dict:
        return replay(self.root, request)

    def tests(self) -> dict:
        return run_tests(self.root)

    def close(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)
