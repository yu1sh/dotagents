---
name: motion-verification
description: Create and verify UI transitions, interactive scenes, game animation or rendered video. Choose checks for the target medium.
---

# Verify motion in its target medium

Establish what changes, what triggers it, how it should feel and where it
ends. Use the project's tools. A static pose or storyboard can help settle
composition when needed. For spatial movement, model the geometry, anatomy,
forces and camera behavior that make the movement convincing.

## Interactive scenes and UI

Use the runtime clock and input appropriate to the scene. Check interruption,
repeated input and state transitions where applicable. Respect reduced-motion
preferences on the web. Play canvas and WebGL scenes in the target runtime
and inspect rendered frames for visual regressions that DOM checks miss.
Headless timings alone cannot establish hardware frame rates.

## Exported video

Set duration, frame rate and output dimensions from the brief. Bound loops
to the export range. For reproducible rendering, derive time from the frame
index and seed random effects. Check timing and any audio synchronization in
the exported file. Inspect timestamped frames around cuts or fast movement
(e.g. with ffmpeg) for jumps, gaps, overlap and clipping.

## Recheck

For a defect, capture the failing view and input sequence or timestamps.
Replay the same movement after the fix. A frozen frame can isolate layout
changes, then check the sequence in motion. Report any unverified playback,
audio or performance claims.

## Sources

- GPT-6.3 Astra guide: developers.openai.com/api/docs/guides/latest-model/gpt-6.3-astra
- Afterlight write-up: developers.openai.com/blog/building-afterlight-with-astra
- Video understanding docs: developers.openai.com/api/docs/guides/tools-video-understanding
- OpenAI plugins: github.com/openai/plugins (game-studio by OpenAI, MIT; hyperframes by HeyGen, Apache-2.0; remotion, MIT; build-web-apps by OpenAI, MIT)
- OpenAI frontend blog, written for GPT-5.4: developers.openai.com/blog/designing-delightful-frontends-with-gpt-5-4
