# TrueForge capability mapping

| TrueForge capability | ProofOps today (prototype) | Next step on TrueForge |
|---|---|---|
| Tool Approval | `orchestrator/pipeline.py: decide()` is the only code path that changes production; requires an explicit approve | Register deploy / rollback / restart as approval-gated tools |
| Sub-agents | `agents/*` each return a typed result to the orchestrator | Run each as a TrueForge sub-agent |
| Memory | `memory/store.py` SQLite fingerprints + proven fixes | Use TrueForge persistent memory |
| Context engineering | `agents/log_reader.py` chunked scan, masked, compact summary | Same logic as a pre-processing step |
| MCP tools & Skills | `mcp_servers/tools.py` + `skills/reproduce-and-test/SKILL.md` | Expose tools via MCP; load the skill in TrueForge |
| Sandboxed execution | `sandbox/runner.py` separate process on a throw-away copy | TrueForge sandbox |

Status: all six behaviours work in the prototype; the TrueForge-native wiring is not done yet.
