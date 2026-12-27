#!/usr/bin/env python3
"""Validate FORGE skills, references, adapters, and routing cases. Standard library only."""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALLOWED = {"name", "description", "license", "compatibility", "metadata"}
errors, warnings = [], []


def frontmatter(path):
    """FORGE frontmatter is deliberately simple: one-line keys, quoted description."""
    m = re.match(r"---\n(.*?)\n---\n(.*)", path.read_text(encoding="utf-8"), re.S)
    if not m:
        errors.append(f"{path}: missing frontmatter")
        return {}, ""
    out = {}
    for line in m[1].splitlines():
        kv = re.fullmatch(r"([a-z-]+): (.+)", line)
        if not kv:
            errors.append(f"{path}: frontmatter line is not 'key: value': {line[:50]}")
        elif kv[2].startswith('"'):
            try:
                out[kv[1]] = json.loads(kv[2])  # a JSON string is valid double-quoted YAML
            except ValueError:
                errors.append(f"{path}: badly quoted value for {kv[1]}")
        else:
            if ": " in kv[2] or " #" in kv[2]:
                errors.append(f"{path}: quote the value of {kv[1]}")
            out[kv[1]] = kv[2]
    return out, m[2]


skills = sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir())
agents_md = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
listing, seen = 0, defaultdict(set)

for d in skills:
    f = d / "SKILL.md"
    if not f.is_file():
        errors.append(f"{d.name}: no SKILL.md")
        continue
    fm, body = frontmatter(f)
    name, desc = fm.get("name", ""), fm.get("description", "")
    if name != d.name:
        errors.append(f"{d.name}: name '{name}' does not match directory")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
        errors.append(f"{d.name}: invalid name")
    if not 1 <= len(desc) <= 1024:
        errors.append(f"{d.name}: description is {len(desc)} characters (1-1024)")
    if "Use " not in desc or "Not for" not in desc:
        errors.append(f"{d.name}: description must say when to use it and what it is not for")
    if set(fm) - ALLOWED:
        errors.append(f"{d.name}: non-portable frontmatter keys {sorted(set(fm) - ALLOWED)}")
    if len(body.splitlines()) > 500:
        errors.append(f"{d.name}: SKILL.md exceeds 500 lines")
    listing += len(name) + len(desc)
    linked = set(re.findall(r"references/[\w.-]+\.md", body))
    actual = {f"references/{p.name}" for p in (d / "references").glob("*.md")}
    for r in sorted(linked - actual):
        errors.append(f"{d.name}: links to missing {r}")
    for r in sorted(actual - linked):
        errors.append(f"{d.name}: {r} is never linked from SKILL.md")
    if f"`{d.name}`" not in agents_md:
        errors.append(f"AGENTS.md: routing table lacks {d.name}")

if listing > 8000:
    warnings.append(f"skill listing is {listing} characters; Codex falls back to an 8,000 limit")

for f in [ROOT / "AGENTS.md", *(ROOT / "skills").rglob("*.md")]:
    text = f.read_text(encoding="utf-8")
    if text.count("```") % 2:
        errors.append(f"{f.relative_to(ROOT)}: unclosed code fence")
    for line in text.splitlines():
        s = line.strip(" -*0123456789.").lower()
        if len(s) > 50 and not s.startswith("|"):
            seen[s].add(str(f.relative_to(ROOT)))
for s, files in seen.items():
    if len(files) > 1:
        warnings.append(f"same line in {', '.join(sorted(files))}: {s[:60]}")

for f, content in {"CLAUDE.md": "@AGENTS.md", "GEMINI.md": "@./AGENTS.md"}.items():
    if (ROOT / f).read_text(encoding="utf-8").strip() != content:
        errors.append(f"{f}: must contain only {content}")

names = {d.name for d in skills}
cases = json.loads((ROOT / "evals/routing-cases.json").read_text(encoding="utf-8"))
ids = [c["id"] for c in cases]
if len(cases) < 20:
    errors.append("evals: fewer than 20 routing cases")
if len(ids) != len(set(ids)):
    errors.append("evals: duplicate case ids")
for c in cases:
    if (set(c["expect"]) | set(c["allow"])) - names:
        errors.append(f"evals: {c['id']} names an unknown skill")
for n in sorted(names - {s for c in cases for s in c["expect"]}):
    errors.append(f"evals: no case expects {n}")

for w in warnings:
    print("WARN ", w)
for e in errors:
    print("ERROR", e)
print(f"{len(skills)} skills, {listing} listing characters, {len(cases)} cases, {len(errors)} errors, {len(warnings)} warnings")
sys.exit(bool(errors))
