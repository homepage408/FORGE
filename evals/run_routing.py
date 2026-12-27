#!/usr/bin/env python3
"""Run the routing cases against a real Claude Code session and record which skills load.

  python3 evals/run_routing.py [--model sonnet] [--only id,id] [--jobs 6] [--out FILE]

Each case uses your Claude quota. FORGE is installed into a throwaway project, user-level
settings and skills are excluded, and a run stops as soon as the agent starts its answer.
"""
import argparse
import json
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FORGE = {p.name for p in (ROOT / "skills").iterdir()}
ANSWER_CHARS = 400  # more visible text than this means routing is over


def run(case, cwd, model, timeout):
    cmd = ["claude", "-p", case["prompt"], "--model", model, "--output-format", "stream-json", "--verbose",
           "--include-partial-messages", "--setting-sources", "project", "--tools", "Skill,Read",
           "--strict-mcp-config", "--no-session-persistence"]
    start = time.time()
    proc = subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True)
    timed_out = threading.Event()
    timer = threading.Timer(timeout, lambda: (timed_out.set(), proc.kill()))
    timer.start()
    loaded, available, chars, finished = [], set(), 0, False
    try:
        for line in proc.stdout:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if e.get("type") == "system" and e.get("subtype") == "init":
                available = set(e.get("skills", []))
            elif e.get("type") == "stream_event":
                chars += len(e["event"].get("delta", {}).get("text", ""))
            elif e.get("type") == "assistant":
                for b in e["message"]["content"]:
                    if b.get("type") == "tool_use" and b.get("name") == "Skill":
                        loaded.append(b["input"].get("skill", ""))
                        chars = 0
            elif e.get("type") == "result":
                finished = not e.get("is_error")
                break
            if chars > ANSWER_CHARS:
                finished = True
                break
    finally:
        timer.cancel()
        proc.kill()
        stderr = proc.stderr.read()
        proc.wait()
    loaded = list(dict.fromkeys(loaded))
    got, want = set(loaded) & FORGE, set(case["expect"])  # skills bundled with the agent are not ours to judge
    if not finished:
        status = "ERROR"
    elif FORGE - available:
        status, stderr = "ERROR", f"skills not discovered: {sorted(FORGE - available)}"
    else:
        status = "PASS" if want <= got and got <= want | set(case["allow"]) else "FAIL"
    note = "timeout" if timed_out.is_set() else stderr.strip()[:200] if status == "ERROR" else ""
    return {**case, "loaded": loaded, "status": status, "seconds": round(time.time() - start, 1), "note": note}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--only", default="")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--timeout", type=int, default=60)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    cases = json.loads((ROOT / "evals/routing-cases.json").read_text(encoding="utf-8"))
    if a.only:
        cases = [c for c in cases if c["id"] in a.only.split(",")]
    with tempfile.TemporaryDirectory(prefix="forge-eval-") as tmp:
        subprocess.run([sys.executable, ROOT / "scripts/install.py", tmp], check=True, stdout=subprocess.DEVNULL)
        with ThreadPoolExecutor(a.jobs) as pool:
            results = list(pool.map(lambda c: run(c, tmp, a.model, a.timeout), cases))
    for r in results:
        print(f"{r['status']:5} {r['id']:22} {r['seconds']:5}s  loaded={','.join(r['loaded']) or '-'}"
              + (f"  expected={','.join(r['expect']) or '-'}" if r["status"] != "PASS" else "") + (f"  {r['note']}" if r["note"] else ""))
    passed = sum(r["status"] == "PASS" for r in results)
    print(f"{passed}/{len(results)} passed ({a.model})")
    if a.out:
        a.out.write_text(json.dumps({"model": a.model, "passed": passed, "total": len(results), "results": results},
                                    indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    sys.exit(passed != len(results))


if __name__ == "__main__":
    main()
