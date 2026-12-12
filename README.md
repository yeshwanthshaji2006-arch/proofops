# ProofOps

**It never guesses. It proves the fix, or says it can't.**

Code Relay 5.0 (WebnD, IIT Bhubaneswar) · Web2 · Agentic AI & Automation × TrueFoundry · Sub-track 02: Engineering & Incident Response
Team **Vertex Vision**: Yeshwanth S (Lead), Sandeep L, Varun C, Rohith S

ProofOps is an incident-response agent. When a production service crashes, it investigates the logs, alerts and recent deploys, **reproduces the crash in an isolated sandbox**, tests candidate fixes against the **full test suite**, and presents a **Proof Card**. Production changes only after a human clicks **Approve**.

> **Rule: Proof or Abstain.** If the crash can't be reproduced, or a fix breaks any test, ProofOps does not suggest a fix. It says "Not proven, human needed".

## What works today
- A demo online shop (`demo_app/`) with 11 tests and **4 incident scenarios**: three code/config/data bugs and one infrastructure fault.
- Sub-agents: **Log Reader** (chunked reading, secrets masked first), **Alert Reader** (timeline), **Change Checker** (suspect deploy + diff), **Classifier** (code bug vs environment), **Reproducer**, **Fixer**.
- A **sandbox** that runs every replay and test run in a separate process on a throw-away copy of the app.
- The **Proof Card**: crash reproduced / fix applied / crash gone / all tests pass, with the real test counts, the cause, the fix diff, the risk and the time taken.
- The **approval gate**: production is changed in exactly one function (`orchestrator/pipeline.py: decide`), and only after Approve. Every decision goes into the audit log, and production is re-checked after the deploy.
- **Incident memory** (SQLite): a repeat incident is recognised by its fingerprint, and the previously proven fix is tried first.
- A **dashboard**: trigger scenarios, watch the agent's steps, read the Proof Card, Approve / Reject.
- 23 automated tests, including end-to-end runs of every scenario.

## Quick start
```bash
pip install -r requirements.txt
python -m pytest -q                         # 23 tests
uvicorn dashboard.server:app --port 8000    # open http://localhost:8000
```
Terminal-only demo:
```bash
python -m scripts.demo bad_deploy --approve
python -m scripts.demo environment          # ProofOps abstains
```
An LLM is optional. Copy `.env.example` to `.env` and set any OpenAI-compatible endpoint (e.g. the TrueFoundry AI Gateway) to add LLM-written fix candidates. Every candidate, from any source, must still pass the same proof.

## Demo scenarios
| Scenario | What breaks | ProofOps outcome |
|---|---|---|
| `bad_deploy` | discount refactor drops a `None` check → `TypeError` on `/checkout` | Proven fix → Approve → live verified |
| `missing_value` | product added without a price → `KeyError` on `/cart` | Proven fix → Approve → live verified |
| `wrong_config` | `tax_rate` deployed as a string → `TypeError` | Proven fix → Approve → live verified |
| `environment` | payment provider times out | **Abstains**: not a code bug, human needed |

## How it works
```
alert → Log Reader · Alert Reader · Change Checker → Classifier
      → Sandbox: reproduce crash → prove candidate fixes (memory → LLM → revert of suspect deploy)
      → Proof Card → HUMAN APPROVAL → deploy / rollback → live re-check → memory + audit log
```

## Project structure
```
agents/            sub-agents: log_reader, alert_reader, change_checker, classifier, reproducer, fixer
orchestrator/      pipeline (Proof Card + approval gate), live environment, paths
sandbox/           isolated replay + test runner
memory/            SQLite incident fingerprints and proven fixes
mcp_servers/       tool layer (logs, alerts, deploy history), shaped for MCP exposure
skills/            reproduce-and-test SKILL.md
dashboard/         FastAPI API + single-page dashboard
demo_app/          demo shop, its tests, and bugs/ scenarios
scripts/           terminal demo
tests/             agent unit tests + end-to-end tests
docs/              TrueForge mapping
```

## TrueForge
ProofOps is designed around TrueForge's capabilities: Tool Approval, Sub-agents, Memory, Context engineering, MCP tools & Skills, and Sandboxed execution. This prototype implements each of them in plain Python behind small interfaces. Moving them onto TrueForge's native runtime is the next step. See [docs/TRUEFORGE.md](docs/TRUEFORGE.md) for exactly what is native and what is an adapter.

## Data and safety
Synthetic data only. Secrets are masked before any analysis. No keys are committed (`.env` is git-ignored).
