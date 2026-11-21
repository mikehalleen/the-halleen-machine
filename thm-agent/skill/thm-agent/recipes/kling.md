# Kling start-end (`kling`)

Workflow names this model has gone by: `api_kling_flf`, `THM-api_kling_flf`, `THM_api_kling_flf`. The name on disk does not matter: `guide <workflow>` prints `model: kling` for any graph that drives it, and points here.

General prompt and reference craft is in `../doctrine/prompting.md`; this file is only what is true of this model.

## Shape

What the model takes, and the facts about its workflows that decide what a prompt can do.

Partner API node (`KlingStartEndFrameNode`), start and end frame, `pro mode / 5s duration /
kling-v1-6`, 16:9, `cfg_scale` 1. Two THM gotchas before writing anything:

- **Duration is baked.** The node carries no `duration` field (the mode string holds it), so
  `length_s` on the bin is ignored and the take is 5 s. 10 s needs a different mode in the
  workflow file, which is the user's to change, not yours.
- **The negative is unreachable.** The graph HAS a `negative_prompt`, but the scan reports
  `has_negative=false`, so a bin's `negative` never reaches it. Kling is the one model here
  that honours negatives, so that is a real gap: say so rather than writing negatives that go
  nowhere.

## Proven

Held on real takes. A rule from a promotion review carries its lesson id.

Nothing proven on a THM take yet.

## Probed

Vendor guidance, or held once: give each one probe take before a batch relies on it.

- Prompt formula: `[shot type] of [subject] [action], [environment], [camera movement],
  [lighting/mood], [style]`, around 40 words; v1.6 wants simpler prompts than later Kling
  versions.
- Camera vocabulary it knows: dolly, tracking, crane/jib, pan, tilt, orbit, handheld,
  steadicam, with a speed word (slow, gentle, rapid).
- Name the end state explicitly on a start-end pair; vague endings are what leave a generation
  spinning at the last frame.

## Failed

What this model does not do, so nobody spends a take learning it again.

Nothing recorded yet.
