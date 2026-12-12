---
name: reproduce-and-test
description: Rebuild a copy of the failing service in the sandbox, replay the crash, apply a candidate fix and run the full test suite.
---
# Reproduce and test (planned)
1. Build an isolated copy of the service at the suspect commit.
2. Replay the failing request or event from the incident.
3. Confirm the crash reproduces. If it does not, stop and report "Not proven".
4. Apply the candidate fix and replay again.
5. Run the full test suite. Any new failure blocks the fix.
