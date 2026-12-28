# Antigravity support

Status: done

## Goal

Install FORGE into a project for Google Antigravity, with documented and tested behavior.

**Out of scope:** global installation, Antigravity plugin packaging, scoped `.agents/rules/`, remote agents.

## Findings (checked 2026-12-28)

- Antigravity reads workspace skills from `.agents/skills/` and always-active rules from `AGENTS.md`, up to the repository root ([skills](https://antigravity.google/docs/skills), [rules](https://antigravity.google/docs/rules)). FORGE already writes both.
- Verified: Antigravity CLI 1.6.4 listed all nine skills and read `AGENTS.md` in a throwaway project installed with `--agents gemini`.
- Antigravity also reads `GEMINI.md`, and rules are cumulative.
- Not yet verified: automatic routing and plan-first behavior in Antigravity.

## Assumptions

- "Install or move to Antigravity" means FORGE itself, per project, alongside the existing agents.
- Gemini CLI support stays.

## Design

Add `antigravity` as a sixth `--agents` value. It uses the shared `.agents/skills` and `AGENTS.md`, so it needs no new files or adapter.

Moving a project to Antigravity only is the existing command with a different value: `--agents antigravity`. The installer already removes what the other agents no longer need and keeps the project's own content.

Trade-off: a separate name adds an option that behaves like `codex`, but users can find it and it can diverge later.

## Steps

1. **Installer:** add `antigravity`. *Check:* installing it alone creates only `.agents/` and `AGENTS.md`; switching from all agents removes `.claude/skills`, `CLAUDE.md`, and `GEMINI.md` but keeps project content; existing installer checks pass.
2. **Real test in `agy`:** six routing prompts (backend, frontend, AI, client, review, none) and one backlog prompt in throwaway projects. *Check:* report which skills load, and whether code stays unchanged before approval. Uses Antigravity quota.
3. **Duplicate rules:** check whether `GEMINI.md` causes `AGENTS.md` to load twice. *Check:* document the result.
4. **Docs:** README setup, usage, compatibility, and "move to Antigravity" command; changelog. *Check:* validator passes and status reflects what was tested.

## Results (2026-12-28, Antigravity CLI 1.6.4, default model, one run each)

- Installer: 13 existing checks and 2 new ones pass.
- Routing: six of six prompts loaded the expected FORGE skill, or none for the trivial question. Similar skills installed globally on the test machine were sometimes loaded as well.
- Plan-first: six of six cases behaved as expected with file tools only. Earlier runs ended without output because non-interactive mode denied terminal commands; the prompts were then extended to say that no terminal was available.
- Duplicate rules: `GEMINI.md` is read but its import is not expanded, so the rules load once.
- Not tested: Antigravity App and IDE.

## Risks

- Routing may be weaker than in Claude Code. If so, report it before changing shared rules, since that would affect every agent.
- Rollback: revert the commit. Installed projects can use `--uninstall`.
