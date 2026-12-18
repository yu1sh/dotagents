---
name: gpt-sol-subagent
description: Delegate a scoped task from Claude Code to GPT-6.2 Sol through `codex exec` as a headless sub-agent — choosing reasoning effort, writing the prompt, isolating edits, and verifying the result. Use only when the user explicitly asks for Sol or Codex; ordinary sub-agents run on Claude Sonnet 5.5 at high effort.---

# GPT-6.2 Sol sub-agent

Claude Code stays the orchestrator: it decides what to delegate, writes the brief, and verifies and integrates the result. Sol does the scoped work.

Source: ChatGPT Learn "モデル" and "Codex での GPT-6.2 のプロンプトの書き方" (read 2026-11-23). Quotes below are from those pages (Japanese AI translation).

## When to delegate

- Delegate only work with a clear deliverable that Sol can finish without asking back. Every `codex exec` call costs ~20k input tokens before any work (measured with a trivial prompt), so do not delegate one-line edits or lookups.
- Good fits: independent workstreams, a second-opinion review, a bounded investigation, bulk edits across files with a clear rule.
- For several independent tasks, run one Sol per task in parallel only when edits do not overlap (see Isolation). Coordination patterns: `coordinate-agents` (independent workstreams), `manage-agent-pair` (two peers, one deliverable), `review-and-merge-prs` (one reviewer per PR).

## Model and effort

Default model: `gpt-6.2-sol` (guide: 「日常的なコーディングや文章作成、複数の資料を使う作業には GPT-6.2 Sol が適しています」).
Use `gpt-6.2-astra` only when the user asks for it, or for demanding end-to-end work spanning code, apps, and research (guide: 「コード、アプリ、調査にまたがる難度の高い作業には、GPT-6.2 Astra を選んでください」). Astra costs 4x Sol per token.

Pick effort from the depth of the task, not its importance:

| Effort (`model_reasoning_effort`) | Use for |
|---|---|
| `low` | Well-scoped, short tasks (「範囲が明確で短時間で終わるタスク」) |
| `medium` (default) | Quick surveys, everyday edits (「短時間で概要をつかむなら、中程度で十分です」) |
| `high` | One suspected cause traced across several systems (「複数のシステムをまたいで追うなら、高が適している場合があります」) |
| `xhigh` | Only when several causes may interact (「複数の原因が互いに影響する可能性があり…超高を検討してください」) |
| `max` / `ultra` | Almost never (「ほとんどのタスクでは Max や Ultra は必要ありません」). `ultra` lets Codex spawn its own sub-agents — only for large work that splits cleanly. |

## Invocation

Codex writes session state under `~/.codex`, so it fails inside the Claude Code Bash sandbox ("Read-only file system"). Run it with `dangerouslyDisableSandbox: true` through the normal permission flow, and close stdin so it does not wait for input.

```bash
codex exec -m gpt-6.2-sol \
  -c model_reasoning_effort='"medium"' \
  -c agents.enabled=false \
  -s read-only \
  -C <project-dir> \
  -o "$SCRATCH/sol-<task>.md" \
  "<brief>" </dev/null
```

- `-s read-only` for investigation/review; `-s workspace-write` only when Sol must edit.
- `-c agents.enabled=false`: the user config makes Codex's own sub-agents available; turn that off for a single scoped task so cost stays predictable. Omit it (and say "use subagents as needed" in the brief) only when the task itself has independent parts.
- `-o` writes Sol's final message to a file; read that instead of the full log.
- Long tasks: use Bash `run_in_background: true` and wait for the completion notice.
- Follow-up on the same task: `codex exec resume --last "<follow-up>"` (do not pass `--ephemeral` if you may resume or want usage recorded).
- Code review of the working tree: `codex exec review` (see `codex exec review --help`).

## Brief template

The guide's core advice: describe the task as you would to a colleague who knows the project, then say what you will check in review, what counts as done, and where to be exhaustive.

```
Goal: <what and why, 1–3 sentences>
Context: <paths, symbols, errors, prior findings — the evidence packet>
Scope: you may edit <files/dirs>; do not touch <...>
Done when: <observable criteria, which tests/commands must pass>
Be exhaustive about: <e.g. every call site / every config file>; elsewhere stop at the first sufficient answer
I will review: <what Claude will check — diff size, tests, edge cases>
Report: changed files, commands run with results, open questions, anything you did not verify
Hygiene: limit concurrent builds/tests; stop background jobs you started and delete your temp files when done
```

Write the brief in English or Japanese; ask for the report in the language Claude needs. Put the evidence in the brief instead of letting Sol rediscover it.

## Isolation for edits

- One writer per file set. For parallel writers, give each its own git worktree (`codex exec --worktree`, or `git worktree add` + `-C`), never the same tree.
- Never let Sol commit, push, or merge unless the user asked; Claude integrates.

## Verify before integrating

- Exit status 0 or a confident report is not proof. Read the diff, rerun the stated checks yourself, and compare against "Done when".
- If the result is wrong, send one targeted follow-up with `resume`; do not re-delegate the whole task blindly.
- Report to the user what Sol did, what Claude verified, and what remains unverified.

## Usage

- Each non-ephemeral run is logged in `~/.codex/sessions/YYYY/MM/DD/rollout-*.jsonl`. The last `"type":"token_count"` event holds `total_token_usage` (input / cached / output / reasoning) and `rate_limits` (5-hour `primary` and weekly `secondary` `used_percent`).
- Check `rate_limits.secondary.used_percent` before a large or Astra run; if it is near 100%, tell the user instead of delegating.
