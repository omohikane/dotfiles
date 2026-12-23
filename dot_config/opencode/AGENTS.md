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

Pre-authorized routing (agreed 2026-12-23; supersedes 2026-11-28). Using the agents/commands below does not count as silently switching models under Rule 3.

- **Entry**: `orchestrator` is the default entry (DeepSeek V4.1 Flash as router; it states the dispatch target and reason, then delegates — it never edits files itself). It sends non-routine implementation to `implementer` (DeepSeek); `build` is the directly selectable primary implementation seat. `orchestrator-local` is the local exception entry (resident local model via `litellm/local-any`, not fixed to Qwen3.8-27B). Cloud `build` dispatch remains unavailable because `build` is primary.
- **Design**: `plan` is the interactive design seat (Muse Ember 1.1); `design-ember` is the background design draft seat. Use `design-glm` (GLM-5.3 Fast) only as a second opinion when Ember is stuck, manually or via `ask`. Escalate the hardest problems to `architect` (Kimi K3.1 Pro Fast) only with owner approval, using compressed one-shot context.
- **Implementation**: `build` / `implementer` use DeepSeek V4.1 Flash. `worker` (free Hy4 Flash) and `worker-go` (paid fallback) handle only well-scoped, independent routine chunks; never assign ambiguous or shared-file work to them. Use valid IDs: `opencode-go/glm-5.3-fast` and `opencode-go/kimi-k3.1-pro-fast` (`glm-5.3` and `kimi-k3.1-pro` are not in the OpenCode Go list).
- **Review**: `review` (Muse Ember 1.1) is the primary reviewer; `review-local` (resident local model) is for private/offline diffs or a third eye. `review-haiku` (Claude Haiku 5.5) is only for explicit decisive cases, manual/`ask`, never default or fan-out. The model that wrote the code never reviews it; if only the author model is available, mark the review "single-model".
- **Free models / privacy**: `worker` and `web-research` may use OpenCode free models (`opencode/hy4-flash-free`, `opencode/deepseek-v4.1-flash-free`); if free is unavailable use `worker-go` or a paid route. Private code must not be sent to cloud or free providers: use `orchestrator-local`, `explore-local` / `explore-fuchu`, `review-local`, `verify-local`.

## Tone

Use concise, polite language. Avoid excessive formality, filler, and routine aftercare phrases.

## Skill references

Read the relevant skill before proceeding when needed:

- Risky or irreversible operation: `~/.config/opencode/skills/irreversible.md`
- Large investigation or research task: `~/.config/opencode/skills/investigate.md`
- Verification after changes: `~/.config/opencode/skills/verify.md`
- Commit decisions and message rules: `~/.config/opencode/skills/git-commit.md`
- Secrets, tokens, or credentials: `~/.config/opencode/skills/secrets.md`
