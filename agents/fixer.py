"""Fixer sub-agent: proposes candidate fixes and proves them in the sandbox.

Candidates, in order: (1) a fix proven earlier for the same fingerprint (memory),
(2) an LLM-written patch if an OpenAI-compatible endpoint is configured,
(3) reverting the suspect deploy's changes. A candidate is accepted only if the
failing request now succeeds AND the full test suite passes.
"""
from __future__ import annotations

import json
import os

import httpx

from sandbox.runner import Sandbox


def llm_candidate(change: dict, log_summary: dict, sbx: Sandbox) -> dict | None:
    base, key, model = os.getenv("LLM_BASE_URL"), os.getenv("LLM_API_KEY"), os.getenv("LLM_MODEL_STRONG")
    if not (base and model and change.get("suspect")):
        return None
    files = {rel: sbx.read(rel) for rel in change["suspect"]["files"]}
    prompt = ("You fix production bugs with the smallest safe change.\n"
              f"Error: {log_summary['error_type']}: {log_summary['message']}\n"
              f"Traceback:\n{log_summary.get('traceback','')}\nRecent deploy diff:\n{change['diff']}\n"
              f"Current files:\n{json.dumps(files)}\n"
              'Reply with JSON only: {"files": {"<path>": "<full new content>"}, "why": "<one line>"}')
    try:
        r = httpx.post(f"{base.rstrip('/')}/chat/completions", timeout=60,
                       headers={"Authorization": f"Bearer {key}"} if key else {},
                       json={"model": model, "temperature": 0,
                             "messages": [{"role": "user", "content": prompt}]})
        text = r.json()["choices"][0]["message"]["content"]
        data = json.loads(text[text.find("{"): text.rfind("}") + 1])
        return {"source": "llm", "files": data["files"], "why": data.get("why", "")}
    except Exception as e:  # the LLM is optional; failures fall through to the next candidate
        return {"source": "llm", "error": str(e)}


def revert_candidate(deploys: list[dict], change: dict) -> dict | None:
    if not change.get("suspect"):
        return None
    d = next(d for d in deploys if d["id"] == change["suspect"]["id"])
    return {"source": "revert", "files": {rel: f["before"] for rel, f in d["files"].items()},
            "why": f"undo the changes introduced by deploy {d['id']}"}


def prove(sbx_factory, candidate: dict, request: dict) -> dict:
    """Apply a candidate in a fresh sandbox; return proof evidence."""
    sbx = sbx_factory()
    try:
        for rel, content in candidate["files"].items():
            sbx.write(rel, content)
        replay = sbx.replay(request)
        tests = sbx.tests()
        crash_gone = replay.get("error_type") is None and (replay.get("status") or 500) < 500
        return {"crash_gone": crash_gone, "replay": replay, "tests": tests, "proven": crash_gone and tests["ok"]}
    finally:
        sbx.close()
