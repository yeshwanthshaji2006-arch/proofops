"""ProofOps orchestrator: runs the sub-agents, builds the Proof Card and enforces the approval gate.

Proof or Abstain: a fix is offered only when the crash was reproduced, the fix removed it
and the full test suite passed. Otherwise the agent abstains and hands over to a human.
"""
from __future__ import annotations

import difflib
import json
import threading
import time

from agents import alert_reader, change_checker, classifier, fixer, log_reader, reproducer
from mcp_servers import tools
from memory.store import Memory, fingerprint
from orchestrator import live
from orchestrator.paths import AUDIT, INCIDENTS, LIVE_APP
from sandbox.runner import Sandbox, replay

_lock = threading.Lock()
memory = Memory()


def _load() -> dict:
    return json.loads(INCIDENTS.read_text()) if INCIDENTS.exists() else {}


def _save(inc: dict) -> None:
    with _lock:
        data = _load()
        data[inc["id"]] = inc
        INCIDENTS.write_text(json.dumps(data, indent=1))


def get(inc_id: str) -> dict | None:
    return _load().get(inc_id)


def list_incidents() -> list[dict]:
    return sorted(_load().values(), key=lambda i: i["created"], reverse=True)


def _step(inc: dict, name: str, fn):
    s = {"name": name, "status": "running", "started": time.time()}
    inc["steps"].append(s); _save(inc)
    try:
        out = fn()
        s.update(status="done", detail=out)
        return out
    except Exception as e:
        s.update(status="failed", detail={"error": f"{type(e).__name__}: {e}"})
        raise
    finally:
        s["seconds"] = round(time.time() - s["started"], 2)
        _save(inc)


def _diff(files: dict) -> str:
    out = []
    for rel, new in files.items():
        old = (LIVE_APP / rel).read_text()
        out.append("".join(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
                                                fromfile=f"a/{rel}", tofile=f"b/{rel}")))
    return "".join(out)


def run(alert: dict) -> dict:
    t0 = time.time()
    inc = {"id": alert["id"], "alert": alert, "created": t0, "steps": [], "status": "investigating",
           "card": None, "decision": None}
    _save(inc)
    lines = tools.read_log_lines()
    logs = _step(inc, "Log Reader: scan logs (chunked, secrets masked)",
                 lambda: log_reader.read(lines, alert["endpoint"]))
    if not logs["found"]:
        return _finish(inc, t0, proven=False, reason="No matching errors in the logs.")
    timeline = _step(inc, "Alert Reader: build timeline", lambda: alert_reader.read(alert, lines))
    change = _step(inc, "Change Checker: find suspect deploy",
                   lambda: change_checker.check(tools.deploy_history(), timeline["first_error_at"]))
    cls = _step(inc, "Classify incident", lambda: classifier.classify(logs, change))
    fp = fingerprint(logs["error_type"], alert["endpoint"], logs["message"])
    known = memory.lookup(fp)
    inc["memory"] = {"fingerprint": fp, "match": bool(known),
                     "previous_seconds": known["seconds"] if known else None}

    sbx = Sandbox(LIVE_APP)
    try:
        rep = _step(inc, "Reproducer: replay failing request in sandbox",
                    lambda: reproducer.reproduce(sbx, logs["request"], logs["error_type"]))
    finally:
        sbx.close()
    if cls["kind"] != "CODE_BUG" or not rep["reproduced"]:
        why = cls["reason"] if cls["kind"] != "CODE_BUG" else "Crash could not be reproduced in the sandbox."
        return _finish(inc, t0, proven=False, reason=why, logs=logs, change=change, reproduced=rep["reproduced"])

    candidates = []
    if known:
        candidates.append({"source": "memory", "files": known["fix_files"], "why": "fix proven for this incident before"})
    if (c := fixer.llm_candidate(change, logs, Sandbox(LIVE_APP))) and "files" in c:
        candidates.append(c)
    if c := fixer.revert_candidate(tools.deploy_history(), change):
        candidates.append(c)

    attempts = []
    for cand in candidates:
        proof = _step(inc, f"Fixer: prove candidate ({cand['source']})",
                      lambda cand=cand: fixer.prove(lambda: Sandbox(LIVE_APP), cand, logs["request"]))
        attempts.append({"source": cand["source"], "proven": proof["proven"], "tests": proof["tests"]["summary"]})
        if proof["proven"]:
            return _finish(inc, t0, proven=True, logs=logs, change=change, reproduced=True,
                           candidate=cand, proof=proof, fp=fp, attempts=attempts)
    return _finish(inc, t0, proven=False, reason="No candidate fix passed both the crash replay and the full test suite.",
                   logs=logs, change=change, reproduced=True, attempts=attempts)


def _finish(inc, t0, proven, reason="", logs=None, change=None, reproduced=False,
            candidate=None, proof=None, fp=None, attempts=None):
    seconds = round(time.time() - t0, 2)
    card = {"proven": proven, "reproduced": reproduced,
            "fix_applied": bool(candidate), "crash_gone": bool(proof and proof["crash_gone"]),
            "tests": proof["tests"] if proof else None, "seconds": seconds,
            "cause": f"{logs['error_type']}: {logs['message']}" if logs else None,
            "suspect": change.get("suspect") if change else None, "attempts": attempts or [],
            "reason": reason}
    if proven:
        card.update(fix_source=candidate["source"], why=candidate.get("why", ""), diff=_diff(candidate["files"]),
                    fix_files=candidate["files"], risk="low" if len(candidate["files"]) == 1 else "medium",
                    action="deploy")
        inc["_fp"] = fp
    else:
        card.update(action="rollback" if change and change.get("suspect") else "escalate")
    inc.update(card=card, status="awaiting_approval" if proven or card["action"] == "rollback" else "needs_human")
    _save(inc)
    return inc


def _audit(entry: dict) -> None:
    data = json.loads(AUDIT.read_text()) if AUDIT.exists() else []
    data.append({"time": time.time(), **entry})
    AUDIT.write_text(json.dumps(data, indent=1))


def audit_log() -> list[dict]:
    return json.loads(AUDIT.read_text()) if AUDIT.exists() else []


def decide(inc_id: str, decision: str, approver: str = "engineer") -> dict:
    """The ONLY place where production is changed, and only after an explicit human decision."""
    inc = get(inc_id)
    if not inc or inc["status"] not in ("awaiting_approval", "needs_human"):
        raise ValueError("incident is not waiting for a decision")
    card = inc["card"]
    result = {}
    if decision == "approve" and card["action"] == "deploy":
        live.deploy_files(card["fix_files"], "fix", f"ProofOps fix for {inc_id}")
        memory.remember(inc["_fp"], *card["cause"].split(": ", 1)[:1], inc["alert"]["endpoint"],
                        card["cause"], card["fix_files"], card["seconds"])
    elif decision == "approve" and card["action"] == "rollback":
        d = next(d for d in tools.deploy_history() if d["id"] == card["suspect"]["id"])
        live.deploy_files({rel: f["before"] for rel, f in d["files"].items()}, "rollback", f"rollback of {d['id']}")
    if decision == "approve" and card["action"] in ("deploy", "rollback"):
        req = next(s["detail"] for s in inc["steps"] if s["name"].startswith("Log Reader"))["request"]
        check = replay(LIVE_APP.parent, req)
        result = {"live_status": check.get("status"), "live_ok": check.get("error_type") is None and (check.get("status") or 500) < 500}
        inc["status"] = "resolved" if result["live_ok"] else "needs_human"
    else:
        inc["status"] = "rejected" if decision == "reject" else inc["status"]
    inc["decision"] = {"decision": decision, "action": card["action"], "by": approver, "time": time.time(), **result}
    _audit({"incident": inc_id, **inc["decision"]})
    _save(inc)
    return inc
