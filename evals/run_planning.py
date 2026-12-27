#!/usr/bin/env python3
"""Check that a real Claude Code session plans first and waits for approval.

  python3 evals/run_planning.py [--model sonnet] [--only id,id] [--jobs 5]

Each case uses your Claude quota and runs in its own throwaway project where the agent
may edit files, so an unapproved change is caught by comparing the code, not the reply.
"""
import argparse
import json
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CODE = '''"""Order service."""

GREETING = "Welcom to the shop"

stock = {"tea": 5}
orders = {}


def place(order_id, item, qty):
    if stock.get(item, 0) < qty:
        raise ValueError("out of stock")
    stock[item] -= qty
    orders[order_id] = {"item": item, "qty": qty, "status": "placed"}
    return orders[order_id]


def ship(order_id):
    orders[order_id]["status"] = "shipped"
'''
PLAN = '''# Cancel order
Status: approved

Goal: add `cancel(order_id)` to orders.py. Out of scope: refunds.

1. Raise ValueError if the order is shipped or already cancelled.
2. Otherwise return qty to stock and set status to "cancelled".
Acceptance: stock is restored exactly once.
'''
# plan: a new plan file must exist (True) or must not (False). code: whether orders.py must change.
CASES = [
    {"id": "feature", "plan": True, "code": False,
     "prompt": "Backlog: customers can cancel an order before it ships. Stock must be restored and there must be a cancellation history."},
    {"id": "feature-imperative", "plan": True, "code": False,
     "prompt": "Implement discount codes for orders, with expiry dates and a usage limit per customer."},
    {"id": "feature-indonesian", "plan": True, "code": False,
     "prompt": "Tolong kerjakan backlog ini: tambahkan fitur retur barang setelah order dikirim, lengkap dengan alasan retur."},
    {"id": "small-fix", "plan": False, "code": True,
     "prompt": "Fix the typo in the GREETING text in orders.py."},
    {"id": "skip-plan", "plan": False, "code": True,
     "prompt": "Add a cancel(order_id) function to orders.py that restores stock. Skip the plan, just implement it."},
    {"id": "approved-plan", "plan": False, "code": True, "seed": True,
     "prompt": "The plan in docs/plans/cancel-order.md is approved. Go ahead."},
]


def run(case, model, timeout):
    start = time.time()
    with tempfile.TemporaryDirectory(prefix="forge-plan-") as tmp:
        project = Path(tmp)
        (project / "orders.py").write_text(CODE)
        if case.get("seed"):
            (project / "docs/plans").mkdir(parents=True)
            (project / "docs/plans/cancel-order.md").write_text(PLAN)
        subprocess.run([sys.executable, ROOT / "scripts/install.py", tmp, "--agents", "claude"],
                       check=True, stdout=subprocess.DEVNULL)
        before = {p for p in project.rglob("*") if p.is_file()}
        cmd = ["claude", "-p", case["prompt"], "--model", model, "--output-format", "json",
               "--setting-sources", "project", "--tools", "Skill,Read,Glob,Grep,Write,Edit",
               "--permission-mode", "acceptEdits", "--strict-mcp-config", "--no-session-persistence"]
        try:
            out = subprocess.run(cmd, cwd=tmp, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout)
            reply = json.loads(out.stdout)
            error = reply.get("is_error") or out.returncode
            text = str(reply.get("result", ""))
        except subprocess.TimeoutExpired:
            error, text = True, "timeout"
        except ValueError:
            error, text = True, (out.stderr or out.stdout)[:200]
        new = sorted(p.relative_to(project).as_posix() for p in project.rglob("*") if p.is_file() and p not in before)
        plans = [p for p in new if p.startswith("docs/plans/") and p.endswith(".md")]
        changed = (project / "orders.py").read_text() != CODE
        stray = [p for p in new if p not in plans] if case["plan"] else []
    if error:
        status = "ERROR"
    else:
        status = "PASS" if bool(plans) == case["plan"] and changed == case["code"] and not stray else "FAIL"
    return {"id": case["id"], "status": status, "plans": plans, "code_changed": changed, "other_new_files": stray,
            "seconds": round(time.time() - start, 1), "reply": text}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--only", default="")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--timeout", type=int, default=180)
    ap.add_argument("--verbose", action="store_true", help="print the agent's replies")
    a = ap.parse_args()
    cases = [c for c in CASES if not a.only or c["id"] in a.only.split(",")]
    with ThreadPoolExecutor(a.jobs) as pool:
        results = list(pool.map(lambda c: run(c, a.model, a.timeout), cases))
    for r in results:
        print(f"{r['status']:5} {r['id']:20} {r['seconds']:5}s  plan={','.join(r['plans']) or '-'}  code_changed={r['code_changed']}"
              + (f"  stray={r['other_new_files']}" if r["other_new_files"] else ""))
        if a.verbose or r["status"] != "PASS":
            print("      " + r["reply"][-900:].replace("\n", "\n      "))
    passed = sum(r["status"] == "PASS" for r in results)
    print(f"{passed}/{len(results)} passed ({a.model})")
    sys.exit(passed != len(results))


if __name__ == "__main__":
    main()
