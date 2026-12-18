---
name: spec-writing
description: Write or revise software requirements, designs, and test or implementation plans so readers can trace what the system does and why.
license: MIT
---

# Specification writing

Describe each operation so readers can trace the actor, trigger or input, observable action, and destination or consumer of the result. These can span adjacent sentences or diagram messages. Preserve uncertainty when the source leaves a decision open.

- English: use [writing rules](references/writing-rules.md) and the [abstract-verb catalog](references/abstract-verbs.md).
- Japanese: use [執筆規則](references/writing-rules.ja.md) and [抽象動詞の一覧](references/abstract-verbs.ja.md).

Read only the pair for the output language. Keep the overview understandable to its audience and include implementation identifiers where readers need them. Explain the mechanism behind causal claims. When using a sequence diagram, name the payload and show what the receiver does with it.

Use the catalog to check for vague operations in the draft. Preserve a term when the required evidence is already clear nearby. Keep the `SW-*` and `AV-*` identifiers when citing rules. If a reference is missing or malformed, apply the usable guidance and disclose the verification gap.
## Attribution

This skill distills specification-focused rules from `k16shikano/japanese-tech-writing`, published at https://gist.github.com/k16shikano/fd287c3133457c4fd8f5601d34aa817d under the Unlicense. This skill's repository license remains MIT.
