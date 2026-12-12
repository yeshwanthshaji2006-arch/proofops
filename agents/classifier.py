"""Classifies an incident as a reproducible CODE_BUG or an ENVIRONMENT issue."""
from __future__ import annotations

ENV_ERRORS = {"TimeoutError", "ConnectionError", "ConnectTimeout", "ReadTimeout", "OSError"}


def classify(log_summary: dict, change: dict) -> dict:
    etype = log_summary.get("error_type")
    if etype in ENV_ERRORS:
        return {"kind": "ENVIRONMENT", "reason": f"{etype} points to an external dependency, not our code"}
    if change.get("suspect"):
        return {"kind": "CODE_BUG", "reason": f"{etype} started after deploy {change['suspect']['id']} "
                                              f"({change['suspect']['note']})"}
    return {"kind": "UNKNOWN", "reason": "no recent deploy explains this error"}
