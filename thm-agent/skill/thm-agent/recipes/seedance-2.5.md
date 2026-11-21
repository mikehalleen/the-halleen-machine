# Seedance 2.5 (`seedance-2.5`)

Workflow names this model has gone by: `api_seedance2_5_r2v`, `api_seedance2_5_r2v_enhanced`. The name on disk does not matter: `guide <workflow>` prints `model: seedance-2.5` for any graph that drives it, and points here.

General prompt and reference craft is in `../doctrine/prompting.md`; this file is only what is true of this model.

## Shape

What the model takes, and the facts about its workflows that decide what a prompt can do.

`guide` says whether the workflow in hand carries its own format guide (the `_enhanced` variant does); the plain one falls back to the app's generic guide, which is wrong for this model: write by this file.

Partner API node (`ByteDance2ReferenceNode`, model `Seedance 2.5`), 4 image slots and 2 video
slots, no start/end frame. Addresses by token: a bound `@handle` is rewritten at submit into
`Image 1` / `Video 2` (positional, no `@`, no angle brackets -- unlike H3's `<Picture n>`),
and `check --bin` warns on an unused handle. Baked 720p, adaptive ratio, default 5 s with
`length_s` driving it, `generate_audio` ON, `video_editing` off, watermark off.

- `quarter` is a no-op on every partner API workflow (the node carries its own resolution and
  there is no frame-count node), so there is no cheap rung: every take is a full spend. Size the
  attempt by duration instead, and expect the returned size to be the node's, not the project's
  canvas (720p adaptive came back 1470x630).

## Proven

Held on real takes. A rule from a promotion review carries its lesson id.

- Label every reference and name the part you want, narrowly: `Image 1 defines the woman's
  face and green jacket only`. A wide label drags the reference's background into the shot;
  an unlabelled reference is the documented way to quietly ruin a take.
- Say which part to USE rather than listing what to leave out; the model has no negative field
  and THM reports `has_negative=false`.
- Split the runtime into whole-second timestamp beats with no gaps and one action each
  (`0-2s: ...`, `2-5s: ...`). An overstuffed range drops beats; an empty one gets filled with
  something you did not ask for.
- **One action per beat is not advice, it is the failure mode.** A 2 s range carrying three
  actions loses the last two silently. Give the beat that matters its own second.
- **A held state beats an action verb.** `the jaws snap shut` never closed the mouth; the close
  described as parts moving (`the upper jaw comes down onto the lower jaw, the lips meet along
  the whole length of the snout, and the teeth disappear behind them`), restated in every later
  beat and closed with a standing line (`from seven seconds to the end the mouth is shut in every
  frame: no teeth, no tongue and no inside of the mouth are visible again`) did it first try.
- **Scale and containment need saying** on a plate the creature can outgrow: `at exactly the size
  it is in that image, its body filling about half the width of the tank` and `stays inside the
  tank ... never climbs onto the grass`. Without both it doubled in size and walked onto the grass.
- The swallow prior is a crocodile throw-back-and-gulp with the mouth open; budget a second of
  open mouth before any seal.

## Probed

Vendor guidance, or held once: give each one probe take before a batch relies on it.

- Several angles of one thing need saying so: `all three images show one lamp`.
- One camera move per beat, from the plain vocabulary (tracking, slow push in, wide
  establishing, handheld, aerial, dolly forward, orbit, rack focus, low angle, top down).
  Stacked moves are a listed failure mode.
- A bound clip is cited for what it contributes and nothing else: `Video 1 defines the camera
  move and the pacing only`.
- Audio is on by default, and the vendor syntax brackets it by kind: music in fullwidth
  parens, effects in angle brackets, speech in braces, captions in lenticular brackets. Write
  it if the clip wants sound, and hand the audio verdict to the user.
- Describe change over time, not a still; a static description is the first listed mistake.

## Failed

What this model does not do, so nobody spends a take learning it again.

Nothing recorded yet.
