#!/usr/bin/env python3
"""Install FORGE into one project. Standard library only.

  python3 scripts/install.py /path/to/project
  python3 scripts/install.py /path/to/project --agents claude,codex
  python3 scripts/install.py /path/to/project --dry-run
  python3 scripts/install.py /path/to/project --uninstall

Re-running updates an existing installation. Files FORGE did not create, and
installed skills that were edited locally, are never replaced without --force.
"""
import argparse
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AGENTS = ("claude", "codex", "copilot", "gemini", "antigravity", "grok")
SHARED = ".agents/skills"
CLAUDE = ".claude/skills"
MANIFEST = ".agents/forge-manifest.json"
BEGIN = "<!-- FORGE:BEGIN (managed by FORGE; edits inside are overwritten) -->"
END = "<!-- FORGE:END -->"


def fail(msg):
    sys.exit(f"error: {msg}")


def digest(folder):
    h = hashlib.sha256()
    for f in sorted(p for p in folder.rglob("*") if p.is_file()):
        h.update(f.relative_to(folder).as_posix().encode() + b"\0" + f.read_bytes() + b"\0")
    return h.hexdigest()


def exists(p):
    return p.exists() or p.is_symlink()


def split_block(text, path):
    """Return (before, after) around the managed block, or None if absent."""
    if BEGIN not in text and END not in text:
        return None
    if text.count(BEGIN) != 1 or text.count(END) != 1 or text.index(BEGIN) > text.index(END):
        fail(f"{path}: FORGE markers are damaged; fix or remove them by hand")
    before, rest = text.split(BEGIN)
    return before, rest.split(END)[1]


class Installer:
    def __init__(self, target, dry):
        self.target, self.dry = target, dry

    def path(self, rel):
        p = self.target / rel
        if not p.parent.resolve().is_relative_to(self.target):
            fail(f"{rel} leads outside the project through a symlink")
        return p

    def act(self, message, fn):
        print(("would " if self.dry else "") + message)
        if not self.dry:
            fn()

    def remove(self, rel):
        p = self.path(rel)
        if exists(p):
            self.act(f"remove {rel}", lambda: p.unlink() if p.is_symlink() or p.is_file() else shutil.rmtree(p))

    def write_block(self, rel, content):
        p = self.path(rel)
        old = p.read_text(encoding="utf-8") if p.exists() else ""
        parts = split_block(old, rel)
        block = f"{BEGIN}\n{content.strip()}\n{END}"
        if parts:
            new = parts[0] + block + parts[1]
        else:
            new = (old.rstrip() + "\n\n" if old.strip() else "") + block + "\n"
        if new != old:
            self.act(f"{'update' if old else 'create'} {rel}", lambda: p.write_text(new, encoding="utf-8"))

    def remove_block(self, rel):
        p = self.path(rel)
        if not p.exists():
            return
        parts = split_block(p.read_text(encoding="utf-8"), rel)
        if not parts:
            return
        rest = "\n\n".join(s.strip() for s in parts if s.strip())
        if rest:
            self.act(f"remove FORGE block from {rel}", lambda: p.write_text(rest + "\n", encoding="utf-8"))
        else:
            self.act(f"remove {rel}", p.unlink)

    def place(self, rel, src, link):
        p = self.path(rel)

        def do():
            p.parent.mkdir(parents=True, exist_ok=True)
            if link:
                os.symlink(link, p, target_is_directory=True)
            else:
                shutil.copytree(src, p)

        self.act(f"{'link' if link else 'copy'} {rel}", do)

    def cleanup(self):
        if self.dry:
            return
        for rel in (SHARED, ".agents", CLAUDE, ".claude"):
            p = self.target / rel
            if p.is_dir() and not p.is_symlink() and not any(p.iterdir()):
                p.rmdir()


def edited(target, rel, recorded):
    """True if an installed entry no longer matches what FORGE put there."""
    p = target / rel
    if not exists(p):
        return False
    if recorded.startswith("link:"):
        return not p.is_symlink() or os.readlink(p) != recorded[5:]
    return p.is_symlink() or not p.is_dir() or digest(p) != recorded


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project", type=Path)
    ap.add_argument("--agents", default="all", help=f"comma-separated: {','.join(AGENTS)} (default: all)")
    ap.add_argument("--copy", action="store_true", help="copy skills for Claude instead of symlinking (use on Windows)")
    ap.add_argument("--dry-run", action="store_true", help="show changes without making them")
    ap.add_argument("--force", action="store_true", help="replace conflicting or locally edited skills")
    ap.add_argument("--uninstall", action="store_true")
    a = ap.parse_args()

    target = a.project.resolve()
    if not target.is_dir():
        fail(f"{target} is not a directory")
    if target == Path.home().resolve():
        fail("FORGE is installed per project, not into the home directory")
    if target == ROOT:
        fail("the target is FORGE itself")
    chosen = set(AGENTS) if a.agents == "all" else {x.strip() for x in a.agents.split(",") if x.strip()}
    if not chosen or chosen - set(AGENTS):
        fail(f"--agents accepts: {', '.join(AGENTS)}")

    ins = Installer(target, a.dry_run)
    mpath = ins.path(MANIFEST)
    installed = json.loads(mpath.read_text(encoding="utf-8"))["entries"] if mpath.exists() else {}
    if a.uninstall and not installed:
        fail("no FORGE installation found in this project")

    # Work out the desired state.
    want = {}
    if not a.uninstall:
        for src in sorted(p for p in (ROOT / "skills").iterdir() if (p / "SKILL.md").is_file()):
            shared = bool(chosen - {"claude"})
            if shared:
                want[f"{SHARED}/{src.name}"] = (src, None)
            if "claude" in chosen:
                link = f"../../{SHARED}/{src.name}" if shared and not a.copy else None
                want[f"{CLAUDE}/{src.name}"] = (src, link)

    # Check everything before changing anything.
    conflicts = [f"{r} (edited since install)" for r, rec in installed.items() if edited(target, r, rec)]
    conflicts += [f"{r} (not created by FORGE)" for r in want if r not in installed and exists(ins.path(r))]
    if conflicts and not a.force:
        fail("nothing was changed. Conflicts:\n  " + "\n  ".join(conflicts) + "\nRe-run with --force to replace them.")
    blocks = {}
    if not a.uninstall:
        blocks["AGENTS.md"] = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        if "claude" in chosen:
            blocks["CLAUDE.md"] = "@AGENTS.md"
        if "gemini" in chosen:
            blocks["GEMINI.md"] = "@./AGENTS.md"
    for rel in ("AGENTS.md", "CLAUDE.md", "GEMINI.md"):
        p = ins.path(rel)
        if p.is_symlink():
            fail(f"{rel} is a symlink; replace it with a regular file first")
        if p.exists():
            split_block(p.read_text(encoding="utf-8"), rel)

    # Apply.
    entries = {}
    for rel in installed:
        if rel not in want:
            ins.remove(rel)
    for rel, (src, link) in want.items():
        record = f"link:{link}" if link else digest(src)
        entries[rel] = record
        if installed.get(rel) == record and exists(ins.path(rel)) and not edited(target, rel, record):
            continue
        ins.remove(rel)
        ins.place(rel, src, link)
    for rel in ("AGENTS.md", "CLAUDE.md", "GEMINI.md"):
        if rel in blocks:
            ins.write_block(rel, blocks[rel])
        else:
            ins.remove_block(rel)
    if a.uninstall:
        ins.remove(MANIFEST)
    elif not a.dry_run:
        mpath.parent.mkdir(parents=True, exist_ok=True)
        mpath.write_text(json.dumps({"entries": entries}, indent=2) + "\n", encoding="utf-8")
    ins.cleanup()
    print("dry run: nothing changed" if a.dry_run else "uninstalled" if a.uninstall else f"installed for: {', '.join(sorted(chosen))}")


if __name__ == "__main__":
    main()
