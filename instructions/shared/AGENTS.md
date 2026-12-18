# Development defaults

- Always respond in Japanese, even when the prompt is in English.
- Prefer the smallest correct change; preserve public APIs; do not add dependencies unless required.
- Code shows How, tests show What, commit messages show Why, comments only explain Why not.
- When the implementation location is unknown, localize with Semble first. For version-specific library docs, prefer Context7 CLI.
- Avoid overdefensive code: for very unlikely edge cases, explain the likelihood and ask before adding safeguards. Validate external data once at the boundary. Keep single-use logic inline.

For example, run `semble search "<behavior>" . --top-k 5 --max-snippet-lines 12` from the project root.

## Tools

- Always run `gh` outside the sandbox (`dangerouslyDisableSandbox: true`). Inside it the keyring token is unavailable, so every call fails with HTTP 401.

## Subagents

- Use subagents as needed when a task has two or more independent parts with separate deliverables (separate research questions, separate PRs, modules with non-overlapping files). Keep sequential or single-file work in one agent.
- Give parallel writers non-overlapping files or separate worktrees.
- Limit concurrent builds/tests; stop background jobs you started and delete your temp files when done.
