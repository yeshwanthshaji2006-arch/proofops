"""Incident memory: fingerprints of past incidents and the fixes that were proven and approved."""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import time
from pathlib import Path

from orchestrator.paths import MEMORY_DB


def fingerprint(error_type: str, endpoint: str, message: str) -> str:
    norm = re.sub(r"\d+(\.\d+)?", "N", message or "").lower().strip()
    return hashlib.sha1(f"{error_type}|{endpoint}|{norm}".encode()).hexdigest()[:16]


class Memory:
    def __init__(self, db: Path = MEMORY_DB):
        db.parent.mkdir(parents=True, exist_ok=True)
        self.con = sqlite3.connect(db, check_same_thread=False)
        self.con.execute("""CREATE TABLE IF NOT EXISTS incidents(
            fp TEXT PRIMARY KEY, error_type TEXT, endpoint TEXT, cause TEXT,
            fix_files TEXT, seconds REAL, first_seen REAL, last_seen REAL, hits INTEGER)""")
        self.con.commit()

    def lookup(self, fp: str) -> dict | None:
        row = self.con.execute("SELECT error_type, endpoint, cause, fix_files, seconds, first_seen, hits "
                               "FROM incidents WHERE fp=?", (fp,)).fetchone()
        if not row:
            return None
        return {"error_type": row[0], "endpoint": row[1], "cause": row[2], "fix_files": json.loads(row[3]),
                "seconds": row[4], "first_seen": row[5], "hits": row[6]}

    def remember(self, fp: str, error_type: str, endpoint: str, cause: str, fix_files: dict, seconds: float):
        now = time.time()
        self.con.execute("""INSERT INTO incidents VALUES(?,?,?,?,?,?,?,?,1)
            ON CONFLICT(fp) DO UPDATE SET last_seen=excluded.last_seen, hits=hits+1""",
                         (fp, error_type, endpoint, cause, json.dumps(fix_files), seconds, now, now))
        self.con.commit()
