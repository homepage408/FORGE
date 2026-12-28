# FORGE

A set of Agent Skills for software engineering work. It is installed **per project** and uses the open [Agent Skills](https://agentskills.io/specification.md) format, so one source works in Claude Code, Codex, GitHub Copilot, Gemini CLI, Google Antigravity, and Grok Build.

## Skills

| Skill | Use it for |
| --- | --- |
| `engineering-brain` | Trade-offs and decisions that span domains |
| `backend-architect` | APIs, databases, auth, queues, concurrency |
| `frontend-engineer` | React, Next.js, UI/UX, and frontend mentoring |
| `ai-engineer` | LLMs, RAG, agents, document AI, evaluation |
| `solution-architect` | Requirements, architecture, estimates, proposals |
| `fde-engineer` | Client meetings, discovery, PoCs, integrations |
| `technical-researcher` | Technology research from primary sources |
| `devops-engineer` | Deployment, CI/CD, infrastructure, observability |
| `code-reviewer` | Code review with findings by severity |

## Installation

Requires Python 3.9 or later and no other dependencies. Run from the FORGE folder:

```bash
python3 scripts/install.py /path/to/project --dry-run                  # preview the changes
python3 scripts/install.py /path/to/project                            # all agents
python3 scripts/install.py /path/to/project --agents claude,gemini     # selected agents
python3 scripts/install.py /path/to/project --uninstall
```

- **Updating:** run the same command again after FORGE changes. `--agents` sets the final state, so list every agent you want to keep.
- **Moving to another agent:** run the command with only the new agent, for example `--agents antigravity`. FORGE files the other agents used are removed, and your project's own content stays.
- **Existing files are safe:** your project's own content in `AGENTS.md`, `CLAUDE.md`, and `GEMINI.md` is preserved. FORGE manages only the part between the `FORGE:BEGIN` and `FORGE:END` markers.
- **Conflicts:** the installer stops without changing anything if a skill with the same name already exists or an installed skill has been edited. `--force` replaces them.
- **Windows:** add `--copy` to avoid symlinks.

Global installation is deliberately unsupported, so the skills do not become active in other projects.

## Using FORGE in a project

### 1. Install it in the project

```bash
cd /path/to/FORGE
python3 scripts/install.py /path/to/project
```

This adds the following to your project:

```
project/
├── AGENTS.md                  # main rules, used by every agent
├── CLAUDE.md                  # imports AGENTS.md
├── GEMINI.md                  # imports AGENTS.md
├── .agents/
│   ├── skills/                # Codex, Copilot, Gemini, Antigravity, Grok
│   └── forge-manifest.json    # installer record, do not delete
└── .claude/skills/            # Claude Code, symlinks to .agents/skills
```

Write project-specific rules (build commands, conventions, folder structure) in `AGENTS.md`, **outside** the `FORGE:BEGIN` and `FORGE:END` markers. Project rules take precedence over FORGE rules.

### 2. Commit it so your team gets it too

```bash
cd /path/to/project
git add AGENTS.md CLAUDE.md GEMINI.md .agents .claude/skills
git commit -m "Add FORGE agent skills"
```

Make sure `.agents` and `.claude/skills` are not in the project's `.gitignore`.

### 3. Open your agent from the project folder

| Agent | Run | Check that skills are found | Invoke manually (optional) |
| --- | --- | --- | --- |
| Claude Code | `claude` | `/skills` | `/backend-architect` |
| Codex | `codex` | `/skills` | `$backend-architect` |
| Copilot CLI | `copilot` | `/skills list`, `/instructions` | `/backend-architect` |
| Gemini CLI | `gemini` | `/skills list`, `/memory show` | Name the skill in your prompt |
| Antigravity CLI | `agy` | Type `/` and look for the skill names | `/backend-architect` |
| Antigravity App | Open the project folder | **Plugins** > **Installed** > **Skills & Rules** | `/backend-architect` |
| Grok Build | `grok` | `grok inspect` (from the terminal) | `/backend-architect` |

All nine FORGE skills should appear. If a session was already open during installation, start a new one. In Copilot, Gemini, and Antigravity CLI, `/skills reload` also works.

Agent-specific setup:

- **Codex:** since version 0.176.0, the initial skill list contains only names, without descriptions. For more accurate automatic selection, add this to `~/.codex/config.toml` and restart Codex. The setting applies to all projects.

  ```toml
  [features]
  omit_skill_descriptions = false
  ```

- **Gemini CLI:** approve the prompt that appears when a skill is activated.
- **Antigravity:** approve terminal commands when asked. In non-interactive mode (`agy -p`), a command that needs approval is denied and the run can end without an answer, so use an interactive session for planning and implementation.
- **Grok Build:** trust the folder when asked, or run `grok --trust`. Otherwise project skills and instructions are not loaded.

### 4. Ask as you normally would

You do not need to name a skill. Examples:

| Prompt | Expected skill |
| --- | --- |
| "How do I build authentication with JWT and refresh tokens?" | `backend-architect` |
| "Build a Next.js login page and the Go API behind it." | `frontend-engineer`, `backend-architect` |
| "I have a client meeting tomorrow. What should I ask?" | `fde-engineer` |
| "Review these changes before I merge." | `code-reviewer` |
| "Why does my container keep restarting?" | `devops-engineer` |

If the right skill is not selected, invoke it manually as shown in step 3. Agents are instructed to reply in the language you write in.

### 5. From backlog item to code

Paste the idea or backlog item, ideally with its acceptance criteria. For a feature or any change that touches several parts, data, a public contract, or security, the agent is instructed to:

1. Study the codebase and write a plan to `docs/plans/<short-name>.md`.
2. Summarize it, list the decisions you need to make, and **stop**.
3. Change code only after you approve, for example with "approved" or a correction to the plan.
4. Keep the plan's status current, so another session or agent can continue with "continue docs/plans/<short-name>.md".

Small, obvious changes are made directly. To skip planning for one task, say "skip the plan". To require it, say "plan this first".

This is an instruction, not a lock. When code must not change before approval, also use your agent's own read-only or plan mode, such as plan mode in Claude Code.

## What is always active?

- **Always loaded:** `AGENTS.md` (routing, communication, honesty, plan-first workflow, and security rules), plus the list of skill names and descriptions (names only by default in Codex).
- **Loaded when relevant:** the body of a `SKILL.md`.
- **Loaded when a skill needs it:** files under `references/`.

No slash commands are required.

## Compatibility

| Agent | Instructions | Skills | Status |
| --- | --- | --- | --- |
| Claude Code | `CLAUDE.md` → `@AGENTS.md` | `.claude/skills` (symlinks) | Tested |
| Codex | `AGENTS.md` | `.agents/skills` | Based on documentation, not yet tested |
| GitHub Copilot | `AGENTS.md` | `.agents/skills` | Based on documentation, not yet tested |
| Gemini CLI | `GEMINI.md` → `@./AGENTS.md` | `.agents/skills` | Based on documentation, not yet tested |
| Google Antigravity | `AGENTS.md` | `.agents/skills` | CLI 1.6.4 tested; App and IDE based on documentation |
| Grok Build | `AGENTS.md` | `.agents/skills` | Based on documentation, not yet tested |

Known limitations:

- **Skill selection is not guaranteed.** The model decides from the descriptions, so results can vary between models and sessions.
- **Claude Code:** a global skill with the same name overrides the project skill.
- **Codex:** automatic selection may be weaker because descriptions are not loaded by default (see the setting above). The skill list is limited to about 2% of the context window. Skills with the same name from different locations are not merged.
- **Copilot and Grok** also read `CLAUDE.md` and `.claude/skills`, so instructions or skills may appear twice when installed alongside Claude. Grok removes duplicate skills by name; Copilot's behavior has not been confirmed.
- **Gemini CLI** asks for confirmation each time a skill is activated. If `context.fileName` has been changed so that `GEMINI.md` is not read, add `AGENTS.md` to that list.
- **Antigravity** also reads `GEMINI.md`, but does not expand its import, so the rules load once when installed alongside Gemini CLI. Global skills in `~/.gemini/config/skills` and `~/.agents/skills` can be selected together with FORGE skills.
- **Grok Build** loads project instructions only after the folder is trusted. Check with `grok inspect`.
- General chat apps, such as Gemini or Grok in a browser, do not read project folders.

Sources: Claude Code [skills](https://code.claude.com/docs/en/skills) and [memory](https://code.claude.com/docs/en/memory), [Codex](https://developers.openai.com/codex/skills), [Copilot](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills), [Gemini CLI](https://geminicli.com/docs/cli/skills/), Antigravity [skills](https://antigravity.google/docs/skills) and [rules](https://antigravity.google/docs/rules), [Grok Build](https://github.com/xai-org/grok-build/blob/main/crates/codegen/xai-grok-pager/docs/user-guide/08-skills.md). Checked on December 27 and 28, 2026.

## Changing or adding skills

1. Edit files in `skills/`, not the installed copies.
2. For a new skill, also add it to the table in `AGENTS.md` and add at least one case to `evals/routing-cases.json`.
3. Run:

```bash
python3 scripts/validate.py
python3 evals/run_routing.py                          # uses your Claude quota
python3 evals/run_routing.py --only backend-jwt       # a single case
python3 evals/run_planning.py                         # plan-first behavior, uses your Claude quota
```

In a test case, `expect` lists skills that must load, `allow` lists skills that may load, and any other FORGE skill counts as a failure. The latest results are in `evals/results-2026-12-27.json`: 37 of 37 passed, one run per case with the Sonnet model.

## License

[MIT](LICENSE). Free to use, modify, and distribute, including in commercial projects, as long as the copyright and license notice is included.
