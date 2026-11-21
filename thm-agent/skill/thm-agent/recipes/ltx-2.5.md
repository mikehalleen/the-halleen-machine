# LTX 2.5 (`ltx-2.5`)

Workflow names this model has gone by: `ltx2.5`, `THM-video_ltx2_5_flf2v`. The name on disk does not matter: `guide <workflow>` prints `model: ltx-2.5` for any graph that drives it, and points here.

General prompt and reference craft is in `../doctrine/prompting.md`; this file is only what is true of this model.

## Shape

What the model takes, and the facts about its workflows that decide what a prompt can do.

Image-to-video with sound, start frame at position 1 and an optional end frame at position 2. The workflow carries its own format guide (`guide` says OWN GUIDE).

- Frames round down to 8n+1: 24 fps lands every whole second, 25 fps only at 8.00 s; keep the project fps and the workflow fps equal.
- Static i2v is usually workflow-side (the img-to-video conditioning strength), not the prompt; report it as a workflow-strength matter instead of rerolling text.

## Proven

Held on real takes. A rule from a promotion review carries its lesson id.

- Plan every clip as start-frame-only: talk-in-place, walk-away/recede, exit-past-camera. Talk-while-approaching is not achievable by frame anchoring; start close or cut wide-to-close across two bins.
- When position 2 is bound it is a target the clip must land on; sample it from the USED portion of a source take (respect any trim) or the clip walks the subject out to match an empty end frame.
- Dialogue needs a chest-up start frame; full-body framing makes the face too small for the audio-to-lip coupling and reads as dubbed.
- Voice: describe it explicitly and identically in every clip of a speaker (`a bright, dry, matter-of-fact woman's voice with an American accent, quick and a little deadpan, speaking at a natural quick pace`), especially faceless clips, or the voice and even the gender change per clip.
- Line shape: `Audio: <voice description> says, '<line>'`; measure the words, the voice and the stress with the `audio` tool (`../doctrine/qc.md`, Audio QC); the read itself stays the user's ear.
- Ending: anchor a target expression (`presses her LIPS TOGETHER into a cool, knowing SMIRK, chin slightly down, one eyebrow raised`), never a prohibition (`NO laugh` failed three seeds); budget 3-5 takes for a specific ending and QC the final second first.
- Post-line instability: the subject invents an exit about 0.5 s after the line; keep length_s short and offer a trim to speech end + 0.45 s, or re-stage the start frame off-axis so there is no corridor to dolly into.
- Walk-and-talk tends to render in slow motion whatever the prompt says. Faster is still prompted first; the speed remap is the fallback in `../doctrine/filmmaking.md`, Hot starts and pacing.
- Never mention text in any field, including the negative; naming it reinforces gibberish on plain surfaces. Fix with a tighter crop.

## Probed

Vendor guidance, or held once: give each one probe take before a batch relies on it.
- Close-ups drift to face the lens at about two seconds, moving background or not: write that the face stays in three-quarter profile for the whole clip and negate a frontal face. Report it when it persists; a trim is never the fix to offer (L0035).
- An end picture fixes only the end. A pose that must hold from the entrance (wings folded, arms down) needs a start picture that shows it, or the entrance cut out in the edit; prompt words and a second seed did not hold it (L0073).

`lesson list --model ltx-2.5` shows lessons filed since the last review: read those as probed too.

## Failed

What this model does not do, so nobody spends a take learning it again.

Nothing recorded yet.
