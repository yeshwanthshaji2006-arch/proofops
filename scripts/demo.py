"""Run the ProofOps demo from the terminal (no browser needed).

    python -m scripts.demo bad_deploy            # investigate and stop at the approval gate
    python -m scripts.demo bad_deploy --approve  # also approve and verify production
"""
import argparse

from orchestrator import live, pipeline


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scenario", choices=["bad_deploy", "missing_value", "wrong_config", "environment"])
    ap.add_argument("--approve", action="store_true")
    ap.add_argument("--keep", action="store_true", help="do not reset production first")
    a = ap.parse_args()
    if not a.keep:
        live.reset()
    inc = pipeline.run(live.trigger(a.scenario))
    for s in inc["steps"]:
        print(f"  [{s['status']}] {s['name']} ({s['seconds']}s)")
    c = inc["card"]
    print("\nPROOF CARD" if c["proven"] else "\nNOT PROVEN: human needed")
    print(f"  reproduced={c['reproduced']} fix_applied={c['fix_applied']} crash_gone={c['crash_gone']} "
          f"tests={c['tests']['summary'] if c['tests'] else '-'}")
    print(f"  cause: {c['cause']}\n  action: {c['action']}  {c.get('reason','')}")
    if c["proven"]:
        print(c["diff"])
    if a.approve and c["action"] in ("deploy", "rollback"):
        inc = pipeline.decide(inc["id"], "approve", "cli")
        print(f"approved -> status={inc['status']} live_ok={inc['decision'].get('live_ok')}")


if __name__ == "__main__":
    main()
