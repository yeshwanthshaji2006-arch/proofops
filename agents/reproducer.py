"""Reproducer sub-agent: replays the failing request inside an isolated sandbox."""
from __future__ import annotations

from sandbox.runner import Sandbox


def reproduce(sbx: Sandbox, request: dict, expected_error: str) -> dict:
    res = sbx.replay(request)
    return {"reproduced": res.get("error_type") == expected_error, "result": res}
