---
name: astra-tune-instructions
description: Audit existing instructions for outdated guidance, unnecessary steps and missing project constraints.
---

# Tune instructions

Inspect the active global and project instructions and their precedence. Limit edits to the requested files. For an audit only, report findings without changing them.

Keep project conventions, safety boundaries, compatibility requirements, output contracts and concrete acceptance checks. Prefer the observable result over prescribing a particular implementation. Check whether a specialized procedure applies to every task that triggers it.

Back up originals before editing. Review the diff. Use $instruction-evaluation to test one rule or skill change at a time, holding the snapshot, model, production reasoning settings and representative prompts fixed. Compare each result before proceeding. Distinguish a combined smoke test from evidence about an individual change. Include a case where the procedure should stay inactive. Report untested assumptions. Restore any guidance whose removal causes a regression.

For proposals, show the diff and wait for approval before replacing files. For authorized changes, apply the agreed scope and verify the active files.

[Historical model-specific examples](references/astra-example.md) are optional context.
