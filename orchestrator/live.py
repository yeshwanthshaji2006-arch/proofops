"""The simulated production environment: a live copy of the demo app, its deploys, logs and alerts."""
from __future__ import annotations

import json
import shutil
import time
import uuid

from orchestrator.paths import ALERTS, AUDIT, BUGS, DEPLOYS, INCIDENTS, LIVE_APP, LOGS, RUNTIME, SOURCE_APP
from sandbox.runner import replay


def reset() -> None:
    """Fresh production: clean app copy, empty logs, alerts, deploys and incidents (memory is kept)."""
    for p in (RUNTIME / "live", RUNTIME / "logs", ALERTS):
        shutil.rmtree(p, ignore_errors=True)
    for f in (DEPLOYS, INCIDENTS, AUDIT):
        f.unlink(missing_ok=True)
    shutil.copytree(SOURCE_APP, LIVE_APP, ignore=shutil.ignore_patterns("bugs", "__pycache__", "env_state.json"))
    LOGS.parent.mkdir(parents=True, exist_ok=True)
    ALERTS.mkdir(parents=True, exist_ok=True)
    DEPLOYS.write_text("[]")


def _record_deploy(kind: str, files: dict, note: str) -> dict:
    hist = json.loads(DEPLOYS.read_text()) if DEPLOYS.exists() else []
    d = {"id": f"d{len(hist) + 1}", "kind": kind, "note": note, "time": time.time(), "files": files}
    hist.append(d)
    DEPLOYS.write_text(json.dumps(hist, indent=1))
    return d


def deploy_files(new_contents: dict, kind: str, note: str) -> dict:
    """Write files to production and record before/after for every file."""
    files = {}
    for rel, content in new_contents.items():
        before = (LIVE_APP / rel).read_text()
        (LIVE_APP / rel).write_text(content)
        files[rel] = {"before": before, "after": content}
    return _record_deploy(kind, files, note)


def log(entry: dict) -> None:
    with LOGS.open("a") as fh:
        fh.write(json.dumps({"ts": time.time(), **entry}) + "\n")


def scenario(name: str) -> dict:
    return json.loads((BUGS / f"{name}.json").read_text())


def trigger(name: str, requests: int = 6) -> dict:
    """Apply a scenario to production, send traffic, write logs and raise an alert."""
    if not LIVE_APP.exists():
        reset()
    sc = scenario(name)
    if sc["kind"] == "deploy":
        new = {}
        for e in sc["edits"]:
            text = (LIVE_APP / e["file"]).read_text()
            if e["find"] not in text:
                raise RuntimeError(f"scenario {name}: target text not found in {e['file']}")
            new[e["file"]] = text.replace(e["find"], e["replace"], 1)
        deploy_files(new, "release", sc["title"])
    else:
        (LIVE_APP / "env_state.json").write_text(json.dumps(sc["env_state"]))
    # healthy background traffic plus the failing call path
    for i in range(requests):
        ok = replay(LIVE_APP.parent, {"method": "GET", "path": "/products"})
        log({"level": "INFO", "path": "/products", "status": ok["status"],
             "msg": "request served", "user_token": f"tok_{uuid.uuid4().hex[:12]}"})
        res = replay(LIVE_APP.parent, sc["request"])
        if res.get("error_type"):
            log({"level": "ERROR", "path": sc["request"]["path"], "status": 500, "error_type": res["error_type"],
                 "error": res["error"], "traceback": res.get("traceback", ""),
                 "request": sc["request"], "api_key": "sk-live-" + uuid.uuid4().hex[:20]})
    alert = {"id": f"inc-{uuid.uuid4().hex[:6]}", "scenario": name, "service": "demo-shop",
             "endpoint": sc["request"]["path"], "fired_at": time.time(),
             "summary": f"5xx spike on {sc['request']['path']}"}
    (ALERTS / f"{int(time.time()*1000)}.json").write_text(json.dumps(alert))
    return alert
