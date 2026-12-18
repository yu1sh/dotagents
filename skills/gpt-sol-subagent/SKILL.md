---
name: gpt-sol-subagent
description: Delegate from Claude Code to Codex only when the user explicitly requests Codex or Sol.
---

Keep Claude responsible for scope and integration. Confirm the requested model and CLI options are available. Follow the host's permissions and worktree workflow. Use read-only access for investigation. For edits, give each worker a distinct scope and acceptance check. Inspect the resulting diff and verify the result before reporting.

For version-specific examples only, see [previous configuration](references/sol-example.md). Verify current support before use.
