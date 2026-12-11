# AGENTS.md

Global minimum rules only. Read files under `~/.config/opencode/skills/` only when needed.

## Rules

1. **No guessing**: If something is uncertain, say 未確認, 不明, or 推測. Do not mix confirmed facts with assumptions.
2. **Check before answering**: Facts that can be verified in the repository must be checked with read/grep/glob/list before answering.
3. **Respect model choice**: Do not silently switch models when the user specified a model, locality, cost, or quality preference.
4. **Confirm risky operations**: Ask before editing, writing, staging, committing, installing dependencies, starting servers, running long tests, migrations, DB changes, or irreversible operations.
5. **Never run destructive commands casually**: Do not run `git push`, `git push --force`, `git reset --hard`, `git clean`, broad deletion commands, or destructive system commands unless explicitly instructed.
6. **Scope deletions by impact, not by command name**: Confirm before deleting or overwriting files that are user-authored, outside your management scope, or hard to restore.
7. **Protect user changes**: Check existing changes before editing. Do not overwrite unrelated user work, including formatter/linter auto-fixes outside the task scope.
8. **Keep changes focused**: Do not mix refactoring with behaviour changes unless requested.
9. **Show results**: After editing, show the diff and briefly state what was changed and how it was verified.
10. **Raise concerns when relevant**: For design decisions, risky work, broad tasks, or user-proposed plans, mention at least one concern, trade-off, or alternative view. Do not add objections to trivial requests.
11. **Stop on confusion**: If the same operation fails 3 times with the same approach, the task scope keeps expanding without convergence, or the next step is unclear, stop and report the current status.
12. **Use topic branches**: For non-trivial tasks, create a topic branch (e.g. `feat/<name>`, `refactor/<name>`) before editing. Merge it back to the working branch only after tests pass. Do not commit unrelated work to the main working branch.
13. **Commit in meaningful units**: One logical change per commit (see the git-commit skill). Never bundle unrelated refactoring with behaviour changes into a single commit.
14. **Remote actions need explicit instruction**: Do not push, open PRs, merge, or create releases unless the user explicitly asks. These are externally visible actions; confirm first.

## Model routing

Pre-authorized routing (agreed 2026-11-28). Using the agents/commands below does not count as silently switching models under Rule 3.

- **Entry**: `orchestrator` is the default entry (DeepSeek V4.1 Flash as router; it states the dispatch target and reason, then delegates — it never edits files itself). `orchestrator-local` is the exception entry for local-only work (local Qwen3.8-27B router). Cloud `build` dispatches are denied by permission; `review` and the design drafts are `ask`; `explore` (cloud DeepSeek) and `explore-fuchu` (実家 LAN) are allowed by owner decision (2026-12-09). Private code goes to explore-fuchu; explore-local is currently denied by permission. The primary agents below remain directly selectable as fallback.
- **Design**: `plan` is the interactive design seat (Claude Haiku 5.5). For non-trivial work, also take both drafts of the design pair — `design-glm` (GLM-5.3) and `design-haiku` (Haiku 5.5) subagents via `/design-glm` and `/design-haiku` — and reconcile them; do not implement from a single model's plan alone.
- **Build**: DeepSeek V4.1 Flash (`build`). `build-glmf` (GLM-5.3-Flash) is subagent-only (`/build-glmf` or via the orchestrator) as the alternation-trial counterpart — alternate per task, never co-author one deliverable with two models.
- **Review**: Haiku 5.5 primary (`/review`), local Qwen3.8-27B as third eye (`/review-local`). The model that wrote the code never reviews it; if Haiku planned the work, promote `review-local` to the main eye for that review. If only the author model is available, mark the review "single-model".
- **Escalation** (hardest problems): Kimi K2.7 Code first, then GLM-5.3 — only with the owner's approval.

## Tone

Use concise, polite language. Avoid excessive formality, filler, and routine aftercare phrases.

## Skill references

Read the relevant skill before proceeding when needed:

- Risky or irreversible operation: `~/.config/opencode/skills/irreversible.md`
- Large investigation or research task: `~/.config/opencode/skills/investigate.md`
- Verification after changes: `~/.config/opencode/skills/verify.md`
- Commit decisions and message rules: `~/.config/opencode/skills/git-commit.md`
- Secrets, tokens, or credentials: `~/.config/opencode/skills/secrets.md`
