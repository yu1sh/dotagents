---
name: review-and-merge-prs
description: Review pull requests awaiting review in separate chats, track fixes, and coordinate authorized merges into main.
---

# Review and Merge Pull Requests

1. Start a separate chat for each pull request awaiting review. Review its changes and report any findings.
2. Track fixes in the corresponding chat and verify that they address the findings.
3. Coordinate the merge order when pull requests depend on or conflict with each other. When authorized, merge each pull request into `main` once its findings are resolved and the repository's merge requirements are met.
4. Report any blockers to the user.

To review a PR with GPT-6.2 Sol, run `codex exec review` per `gpt-sol-subagent` (read-only, `medium` effort; `high` only when the change spans several systems) and verify its findings before reporting.
