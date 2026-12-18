---
name: semantic-code-search
description: Locate implementation code with Semble when the behavior is known and the file or symbol is unknown.
---

# Semantic code search

For known errors, identifiers, paths, or literal strings, search with `rg`. For an implementation described by behavior or architecture, run Semble CLI from the repository root:

`semble search "<specific behavior or concept>" . --top-k 5 --max-snippet-lines 12`

Read the relevant returned ranges, then use exact searches once you have a symbol or path. Broaden only if the evidence falls short. Use the CLI directly. This skill requires neither the Semble MCP server nor a subagent.
