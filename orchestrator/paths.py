"""Runtime locations. Everything under data/runtime is generated and git-ignored."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE_APP = ROOT / "demo_app"
BUGS = SOURCE_APP / "bugs"
RUNTIME = ROOT / "data" / "runtime"
LIVE_ROOT = RUNTIME / "live"          # PYTHONPATH root of the "production" copy
LIVE_APP = LIVE_ROOT / "demo_app"
LOGS = RUNTIME / "logs" / "app.log"
ALERTS = RUNTIME / "alerts"
DEPLOYS = RUNTIME / "deploys.json"
INCIDENTS = RUNTIME / "incidents.json"
AUDIT = RUNTIME / "audit.json"
MEMORY_DB = RUNTIME / "memory.db"
