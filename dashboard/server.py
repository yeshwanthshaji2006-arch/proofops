"""ProofOps API + dashboard. Run: uvicorn dashboard.server:app --port 8000"""
from __future__ import annotations

import threading
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from orchestrator import live, pipeline
from orchestrator.paths import BUGS, LIVE_APP

app = FastAPI(title="ProofOps")
STATIC = Path(__file__).parent / "static"


class Decision(BaseModel):
    decision: str  # "approve" | "reject"
    approver: str = "engineer"


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/api/scenarios")
def scenarios():
    return [{"name": p.stem, **{k: v for k, v in live.scenario(p.stem).items() if k in ("title", "kind")}}
            for p in sorted(BUGS.glob("*.json"))]


@app.post("/api/reset")
def reset():
    live.reset()
    return {"ok": True}


@app.post("/api/trigger/{name}")
def trigger(name: str):
    if not (BUGS / f"{name}.json").exists():
        raise HTTPException(404, "unknown scenario")
    if not LIVE_APP.exists():
        live.reset()
    alert = live.trigger(name)
    threading.Thread(target=pipeline.run, args=(alert,), daemon=True).start()
    return alert


@app.get("/api/incidents")
def incidents():
    return pipeline.list_incidents()


@app.get("/api/incidents/{inc_id}")
def incident(inc_id: str):
    inc = pipeline.get(inc_id)
    if not inc:
        raise HTTPException(404)
    return inc


@app.post("/api/incidents/{inc_id}/decision")
def decision(inc_id: str, body: Decision):
    if body.decision not in ("approve", "reject"):
        raise HTTPException(400, "decision must be approve or reject")
    try:
        return pipeline.decide(inc_id, body.decision, body.approver)
    except ValueError as e:
        raise HTTPException(409, str(e))


@app.get("/api/audit")
def audit():
    return pipeline.audit_log()
