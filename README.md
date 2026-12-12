# ProofOps

**It never guesses. It proves the fix, or says it can't.**

Code Relay 5.0 (WebnD, IIT Bhubaneswar) · Web2 · Agentic AI & Automation × TrueFoundry · Sub-track 02: Engineering & Incident Response
Team **Vertex Vision**: Yeshwanth S (Lead), Sandeep L, Varun C, Rohith S

> **Status: Round 1 project scaffold.** This repository holds the planned architecture and folder structure. Implementation is built in Round 2. It is not yet a working prototype.

## The problem
When a production app crashes, the on-call engineer has to dig through huge logs, recent code changes and alerts to find the cause. AI helpers today read the logs and *guess* a fix. A wrong guess pushed live can make the outage worse.

## What ProofOps does
ProofOps is an incident-response agent built on **TrueForge**. It investigates a crash, **reproduces it in a sandbox**, tests a fix, and hands the engineer a **Proof Card**. Nothing touches the live system until a human clicks **Approve**.

**Rule: Proof or Abstain.** If any proof step fails, ProofOps does not suggest a fix. It says "I can't prove this, a human is needed" and offers a rollback, also behind approval.

## How it works
```
Alert → TrueForge orchestrator → sub-agents (Logs · Changes · Alerts)
      → classifier (code bug vs environment issue)
      → sandbox: reproduce → fix → full test suite
      → Proof Card → HUMAN APPROVAL → deploy / rollback → memory update
```

### The Proof Card
| Check | Result |
|---|---|
| Crash reproduced | yes / no |
| Fix applied | yes / no |
| Crash gone | yes / no |
| All old tests pass | yes / no |
| Likely cause, fix diff, risk level | shown |
| Action | Approve / Reject |

## TrueForge capabilities used (all 6)
| Capability | Where | Why the agent fails without it |
|---|---|---|
| Tool Approval (compulsory) | Deploy fix, rollback, restart service | Unproven changes could hit production |
| Sub-agents | Log Reader, Change Checker, Alert Reader, Reproducer, Fixer | One agent overloads on mixed evidence |
| Memory | Incident fingerprints + proven fixes | Every repeat crash starts from zero |
| Context engineering | Chunking and summarising huge logs, secrets masked | Logs overflow the model context |
| MCP tools & Skills | Git, log store, alerts, `reproduce-and-test` skill | No access to real system data |
| Sandboxed execution | Reproduce, fix, run tests | Nothing can be proven safely |

## Failure drill
| Failure | Response | How the human finds out |
|---|---|---|
| Can't reproduce | Abstains, suggests rollback | Proof Card shows NOT PROVEN |
| Fix breaks other tests | Blocks the fix | Card lists failing tests |
| Tool / data source down | Retries, lowers confidence | Report states what it couldn't check |

## Repository structure
```
proofops/
├── agents/
│   ├── log_reader/        # chunk + summarise logs, mask secrets
│   ├── change_checker/    # recent commits, deploys, config changes
│   ├── alert_reader/      # metrics, incident timeline
│   ├── reproducer/        # rebuild + replay crash in sandbox
│   └── fixer/             # candidate fix + test results
├── orchestrator/          # TrueForge workflow, classifier, approval gate
├── memory/                # incident fingerprint store
├── mcp_servers/           # Git, logs, alerts, test-runner connectors
├── skills/
│   └── reproduce-and-test/SKILL.md
├── sandbox/               # sandbox configuration
├── dashboard/             # Proof Card UI (Approve / Reject)
├── demo_app/              # demo shop app
│   └── bugs/              # 3 planted bugs: bad deploy, missing value, wrong config
├── data/                  # synthetic logs and alerts only
├── docs/
└── tests/
```

## Planned tech stack
TrueForge (TrueFoundry) · open-source / free-tier LLMs · Python (FastAPI) · SQLite · React · Docker

## Data and safety
Synthetic data only. No real customer data. No keys committed.
