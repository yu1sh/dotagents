---
name: model-routing
description: Choose models, reasoning effort, and reviewers in Claude Code. Claude Code でのモデル・推論強度・レビュー担当の選定に使う。
---

# Model routing

Explicit user instructions and CLAUDE.md / AGENTS.md take priority. Work in the current agent unless the task has a separable part. The reasons behind these choices are in `~/Documents/ai-model-guide.md`; read it only when the user asks why.

- The main session and all sub-agents use Sonnet 5.5 at high effort. Do not override this per call.
- Use Opus 5.5 high (review, or best-quality one-off work) or Haiku 5.5 medium (saving usage limits) only when the user asks for it.
- Use Sol or Codex only when the user asks for it, following the `gpt-sol-subagent` skill.

## Review of an important change

Important means auth or permissions, data deletion or migration, public APIs, concurrency, or a large multi-file diff. Run an additional Claude review only when the user asks.

```bash
git diff HEAD | claude -p "Review this diff for bugs. Also read these untracked files: <paths or none>. Report findings only." \
  --model claude-opus-5-5 --effort high --tools "Read,Grep,Glob"
```

`git diff HEAD` leaves out untracked files, so name them in the prompt. Check each finding against the code, fix confirmed findings, and report the outcome. If the review could not run, say so.
