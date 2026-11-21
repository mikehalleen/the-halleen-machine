# Seedance 1.5 pro (`seedance-1.5`)

Workflow names this model has gone by: `api_bytedace_seedance1_5_i2v`, `api_bytedace_seedance1_5_flf2v`, `THM-api_bytedace_seedance1_5_i2v`, `THM-api_bytedace_seedance1_5_flf2v`. The name on disk does not matter: `guide <workflow>` prints `model: seedance-1.5` for any graph that drives it, and points here.

General prompt and reference craft is in `../doctrine/prompting.md`; this file is only what is true of this model.

## Shape

What the model takes, and the facts about its workflows that decide what a prompt can do.

Partner API nodes (`ByteDanceImageToVideoNode`, `ByteDanceFirstLastFrameNode`, model
`seedance-1-5-pro-251215`). i2v takes a start frame only, flf2v start and end. Baked 1080p,
adaptive ratio, `camera_fixed` and `generate_audio` off, default 4 s; the bin's `length_s`
drives the node's duration (vendor range 4-12 s, whole seconds). No negative encoder, no
LoRA, no handles: the prompt is plain prose and `@tokens` in it resolve to the referenced
bin's plain name, so write the subject in words. Vendor rules below are from the model's
prompting guide, not yet proven on a THM take -- probe before trusting.

## Proven

Held on real takes. A rule from a promotion review carries its lesson id.

- Posture is baked into the start frame: a seated still never stood up, and three takes and a doubled length bought nothing (dance-crew).
- No negative reaches the node: write per-frame invariants positively and restate them in the ending sentence, where drift is worst (dance-crew).
- A first/last pair needs matching light language on both frames (`same cool pink-purple lighting as the wide shots, no warm orange`), or the clip drifts from one colour to the other (dance-crew).

## Probed

Vendor guidance, or held once: give each one probe take before a batch relies on it.

- The frames already say what the scene looks like; the prompt is what MOVES. On flf2v write
  the bridge (motion, camera path, pacing) rather than re-describing either frame.
- Vendor ordering: composition, then subject, then camera, then mood. It locks the frame
  before inventing motion; contradictory clauses ("peaceful" + "frantic") produce artifacts
  with no error.
- Audio is generated from the prompt when `generate_audio` is on: dialogue in quotation marks
  first (`"Ladies and gentlemen..."`), then comma-separated ambient sounds. THM leaves audio
  off on both workflows, so drop sound clauses unless the workflow file changes; never claim
  an audio QC either way.
- Prefer `camera_fixed: true` phrasing in the node over a "static camera" clause when the
  subject should move inside a locked frame; temporal artifacts answer to less motion in the
  prompt, not more words.
- 5 s transitions stay tighter than 10 s on flf2v; take the longer duration only when the two
  frames are far apart.

## Failed

What this model does not do, so nobody spends a take learning it again.

- Scripted dialogue: the partner audio was unusable for scripted lines (dance-crew).
