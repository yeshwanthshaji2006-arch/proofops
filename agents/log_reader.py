"""Log Reader sub-agent: reads logs in chunks, masks secrets first, returns an error signature."""
from __future__ import annotations

import json
import re
from collections import Counter

SECRET_PATTERNS = [
    (re.compile(r"sk-[A-Za-z0-9-]{10,}"), "sk-***"),
    (re.compile(r"tok_[A-Za-z0-9]{6,}"), "tok_***"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "***@***"),
]
SECRET_KEYS = {"api_key", "user_token", "password", "authorization"}


def mask(text: str) -> str:
    for pat, repl in SECRET_PATTERNS:
        text = pat.sub(repl, text)
    return text


def read(lines: list[str], endpoint: str, chunk_size: int = 200) -> dict:
    """Context engineering: logs are scanned chunk by chunk and only a compact summary is kept."""
    errors, sample, masked = Counter(), None, 0
    total = 0
    for start in range(0, len(lines), chunk_size):
        for raw in lines[start:start + chunk_size]:
            total += 1
            try:
                e = json.loads(raw)
            except json.JSONDecodeError:
                continue
            for k in list(e):
                if k in SECRET_KEYS:
                    e[k] = "***"; masked += 1
            if e.get("level") == "ERROR" and e.get("path") == endpoint:
                errors[(e["error_type"], mask(e["error"]))] += 1
                sample = sample or {k: (mask(v) if isinstance(v, str) else v) for k, v in e.items()}
    if not errors:
        return {"found": False, "lines_scanned": total, "secrets_masked": masked}
    (etype, msg), count = errors.most_common(1)[0]
    return {"found": True, "error_type": etype, "message": msg, "count": count, "lines_scanned": total,
            "chunks": (total + chunk_size - 1) // chunk_size, "secrets_masked": masked,
            "request": sample.get("request"), "traceback": sample.get("traceback", "")[-1200:]}
