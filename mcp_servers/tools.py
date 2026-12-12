"""Tool layer used by the sub-agents: logs, alerts, deploy history, sandbox.

Each tool is a plain function with a small, typed contract so it can be exposed as an
MCP tool through TrueForge without changing the agents (see docs/TRUEFORGE.md).
"""
from __future__ import annotations

import json
from pathlib import Path

from orchestrator.paths import ALERTS, DEPLOYS, LOGS


def read_log_lines(path: Path = LOGS) -> list[str]:
    return path.read_text().splitlines() if path.exists() else []


def latest_alert() -> dict | None:
    files = sorted(ALERTS.glob("*.json"))
    return json.loads(files[-1].read_text()) if files else None


def deploy_history() -> list[dict]:
    return json.loads(DEPLOYS.read_text()) if DEPLOYS.exists() else []


TOOLS = {
    "logs.read": read_log_lines,
    "alerts.latest": latest_alert,
    "deploys.history": deploy_history,
}
