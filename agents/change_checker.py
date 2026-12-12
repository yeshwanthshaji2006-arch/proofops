"""Change Checker sub-agent: finds the most recent deploy before the first error and shows its diff."""
from __future__ import annotations

import difflib


def check(deploys: list[dict], first_error_at: float | None) -> dict:
    releases = [d for d in deploys if d["kind"] == "release" and (first_error_at is None or d["time"] <= first_error_at)]
    if not releases:
        return {"suspect": None, "diff": ""}
    d = releases[-1]
    diff = "".join(
        "".join(difflib.unified_diff(f["before"].splitlines(True), f["after"].splitlines(True),
                                     fromfile=f"a/{rel}", tofile=f"b/{rel}"))
        for rel, f in d["files"].items())
    return {"suspect": {"id": d["id"], "note": d["note"], "files": list(d["files"])}, "diff": diff}
