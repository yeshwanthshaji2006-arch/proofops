"""Alert Reader sub-agent: builds the incident timeline from the alert and the logs."""
from __future__ import annotations

import json


def read(alert: dict, lines: list[str]) -> dict:
    first_error, errors, requests = None, 0, 0
    for raw in lines:
        try:
            e = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if e.get("path") == alert["endpoint"]:
            requests += 1
            if e.get("level") == "ERROR":
                errors += 1
                first_error = first_error or e["ts"]
    return {"service": alert["service"], "endpoint": alert["endpoint"], "first_error_at": first_error,
            "error_rate": round(errors / requests, 2) if requests else 0.0, "errors": errors}
