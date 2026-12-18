---
name: ui-verification
description: Build or repair interfaces when layout, interaction states, or visual fidelity need targeted verification.
---

# Build and verify interfaces

Start from the user task and the affected states. For an existing interface, inspect
the surrounding screens, components, tokens and interaction patterns. Keep the
change local and reuse the design system unless a redesign is requested.

For a new design, derive layout, type, spacing and component states from the
brief and real content. If the visual direction needs exploration, choose a
suitable sketch, prototype or generated image. Seek approval when requested or
when the choice materially changes scope. A supplied or accepted design guides
fidelity. Resolve responsive behavior and states missing from that design using
existing conventions.

## Check the result

- For a visual bug, save the original view, viewport and steps. Replay the
  same interaction after the fix and compare the renders.
- Inspect the changed area in the running app. On the web, check browser
  errors and relevant viewport sizes, including narrow and wide layouts
  when responsive behavior is affected. Compare against a reference if supplied.
- Exercise relevant keyboard, focus, pointer, validation and loading states.
  Check readability, contrast, clipping and overflow with realistic content.
- Fix observed regressions and repeat the affected checks. Report any
  remaining discrepancies or checks the environment prevented.

## Sources

- OpenAI plugins, build-web-apps (MIT), skills frontend-app-builder and frontend-testing-debugging: github.com/openai/plugins
- OpenAI frontend blog, written for GPT-5.4: developers.openai.com/blog/designing-delightful-frontends-with-gpt-5-4
- Codex prompting docs: learn.chatgpt.com/docs/prompting
- Afterlight write-up: developers.openai.com/blog/building-afterlight-with-astra
- GPT-6.3 Astra guide: developers.openai.com/api/docs/guides/latest-model/gpt-6.3-astra
