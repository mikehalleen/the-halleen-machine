# QC

How the agent judges a take, what it writes down, and what it does next. QC is the only thing
that turns a render into a decision; `history --bin <id>` shows the next
session nothing but the marks and notes you leave here.

## What QC is

- QC is **agent vision on thumbnails**. You fetch the take with `thumb`, look
  at it, decide, and `mark_take` it with `pass`, `fail`, or `in_progress` and
  a note. Nothing else counts as QC.
- **Never file size.** Byte count, resolution, mtime, or any other non-vision
  proxy is not a verdict. A bigger file is not a better take.
- **A mechanical sweep is not QC.** Duration-vs-length_s, a present audio
  stream, a playable container: those prove the file exists and plays. They
  never make a take pass. A sweep reported as QC is a lie; a real sweep with
  "0 flags" has missed oversized props, wrong actions, and forbidden faces.
- **A user comment on one axis resolves one axis.** "The slow-mo looks good"
  clears motion speed and nothing else. Identity, hands, count, wardrobe,
  background, and text are still open until you have looked at them. A scoped
  remark is not a pass.
- A pass is a claim about every axis at once. If you have not checked an
  axis, the take is `in_progress` with the unchecked axis named in the note.
- A pass is a claim about one rung. A draft that passes has passed what a
  draft can show ("Rung gates" below); the note says so.

## Sizes

`thumb <media> --out f.webp --size grid|detail|poster|file`

| size | use it for |
|---|---|
| `grid` | triage: which takes are worth a closer look, obvious count and framing failures, ruling a take out |
| `detail` | the verdict: identity, hands, wardrobe, text, background anchors; every pass comes from a `detail` read |
| `poster` | the user-facing frame when you need to describe what they will see; rarely needed for a verdict |
| `file` | only when resolution itself is the question (fine text, a label, a hand at small scale you will crop and upscale) |

Video: `frames <media> --out sheet.webp --n 4` gives a contact sheet. Four
frames is the default and covers most clips. Go to 6 or 8 (`--n 8` is the cap)
for multi-subject clips, clips whose important beat lands late, and anything
already contested. Mid frames are where defects hide: the first frame is the
start reference and the last frame converges to any end reference, so a clean
first and last frame proves nothing about the middle.

Do not raise frame count by habit. Four for routine, eight for risk.

Limb and tail counts on a moving body are the exception: check them at 5 frames a second
through the action (`ffmpeg -vf fps=5,tile`), not 8 frames across the take. A second tail
that showed for 1.5 s passed an 8-frame check. Before the clip, trace the start picture head
to tail: if the body crosses itself or shows any extra end, remake the picture with the body
in one plain line (L0064).

## The spec check

Every shot bin carries its spec in its `description`: the one-liner written for the card
(`filmmaking.md`, "The shot spec"), which says the size, the angle, who is where, where
they look and what the camera does. `bin <id>` prints it. **Read it before you look at the
take**, then test the take against it, field by field, before any other axis. The standing
rules below ("every performer keeps moving", "count the dancers") apply only where the
shot's own description says so: a take that does what its description asks is not failed
for breaking a habit of yours (L0012).

| field | how to check it | at which thumbnail |
|---|---|---|
| size | find where the frame cuts the body, then measure head height over frame height against the band in `filmmaking.md` | `grid` |
| angle | find the horizon (or a far horizontal) against the subject's eyes; read the facing from the far cheek | `grid` |
| headroom | the gap above the head over the frame height, against the band for that size | `grid` |
| lead room | the face's centre between 0.30 and 0.45 of the width from the edge behind it | `grid` |
| screen direction | each named person on their stated side; the mover's travel the stated way; the same in the first and last frame | `grid`, every sampled frame |
| eyeline | where the eyes point, by frame direction; against the master two-shot of the scene | `detail` |
| movement | one fixed background anchor in the first and last frame: did it hold, slide, or change size | `frames` |
| count | people counted in every sampled frame; single things counted (one phone, one wheel) | `detail`, every sampled frame |

A number beats an impression. Estimate the fraction and write it ("head 0.29 of frame:
medium, as asked"; "headroom 0.22: loose"). **If `tools` lists a `frame` tool**, run it and
quote its numbers instead of your estimate; its `GUIDE.md` says which verb answers which
field and what it cannot judge. Without it, the estimate by eye is the check, and it is
enough: the bands in `filmmaking.md` are wide enough to read from a thumbnail. Horizon and
camera height are always by eye.

A take that misses a field of its spec **fails on that field**, named, even when it is a
handsome frame: the neighbours it has to cut against were planned around the spec. The one
exception is the user's: when they pick a take that departs from the spec, the take is
right and the description is wrong. Rewrite the description to match what they picked.

A bin with no spec in its description (an older bin, a bin the user made) gets one written
from its current take the first time you QC it, in a `set_bin_field description`, so the
next take has something to be checked against.

## Method

1. **Compare against the bound references, not the plan.** `bin <id>` lists
   what is bound; the bound plate is ground truth for identity, garment,
   location, and scale. A plan, a brief, or your own memory of what was bound
   is a snapshot that went stale the moment the user rebound something. When
   a take disagrees with your expectation, check the binding before you call
   it drift. Judging a render against a plan while the user had rebound the
   outfit has produced a false "drift" report on a take that matched its plate
   exactly.
2. **Anchor-based background consistency.** Pick one fixed element visible
   across the frames (a light panel, a doorway, a horizon line) and check that
   everything else keeps its spatial relationship to it. Separately track one
   object's size and shape through the frames. Judging each frame alone misses
   furniture that relocates and props that grow.
3. **Count heads, then tick every identity once.** On any group frame: count
   the people first and compare to the intended number; then tick each named
   identity present exactly once; then scan the background for a clone. A
   group take that "looks dynamic" with one dancer duplicated and one missing
   is a fail. Do this before any other axis.
4. **Judge the clip, not the frames.** Motion has to accumulate across the
   clip. Near-static for most of the clip then a jump at the end is a fail
   even when every sampled frame is individually clean. A defect that spans
   the middle of the clip fails the take even if the last frame is clean;
   viewers watch the whole clip, and "it clears up by the end" is not a
   standard.
5. **A still verdict can invert in motion.** A composition that is marginal
   on the still (a subject near the frame edge, a prop that could crowd the
   subject once they move) may hold or may not once the video model gets it.
   Do not resolve that from the still; flag it as "your eye in motion
   decides" and let the user or the clip settle it.
6. **Re-verify the full constraint list on every regen.** Fixing the one
   defect that motivated the reroll does not pass the new take. Check every
   explicit constraint again, independently: framing, in-frame persistence,
   count, wardrobe, expression, motion direction. One constraint holding is
   no evidence another still does.
7. **Canon comes from the user-named reference, never the majority of recent
   takes.** When the user points at a take ("like take 3"), diff every
   attribute against that image. Majority-vote consistency amplifies your own
   earlier mistake and then propagates it.
8. **Audit plates like renders.** A reference with a missing arm or a wrong
   garment propagates into every bin that binds it. Look at the plate.
9. **Small subjects: crop and upscale.** At `grid` size a person in a wide
   frame is a few dozen pixels. Use `file`, crop each subject, upscale, and
   check head, torso, legs, and shoes against the plate per subject.
10. **Check the start reference before blaming the video model.** A clip that
    carries a defect is often faithfully following a still that already had
    it. Diff the still first; a still-level defect is fixed in the still's bin.
11. **Geography and anatomy before faces, on every keyframe and every
    sampled frame.** In this order: which side of the set's line each person
    is on (a bar counter is the line: the camera on the bartender's side, the
    customers behind the counter, nobody on the camera's side); left/right
    against the established line; heads; hands per person (two each, count
    them in every frame, not once); props that must be single (one phone, one
    basket). A diagonal or off-axis angle is where "which side of the counter"
    goes wrong silently: find the near edge of the counter and check the
    person is behind it. On online-gaming the user caught a person on the
    wrong side of the bar, a third hand that was already in the keyframe, and
    an extra stranger, all after my pass; each was visible in the still.
12. **Continuity against the established takes, item by item.** Wardrobe
    pieces (long sleeves, cap), accessories that must not appear (a watch),
    prop variants (whose phone has which case), what is on the bar. A new
    keyframe that "looks right" grew a wristwatch and swapped Dev's red phone
    case for black.
13. **Check the corners, not just the faces.** An object named anywhere in the prompt, a
    look's off-screen target included, can be drawn into the frame: a monitor sat in the
    bottom-right foreground of a take whose faces were all correct. Sweep the four
    corners and the frame edges for anything the set never had (L0007).
14. **Speed and distance are measured.** When the beat asks for speed, a moving car is
    not enough: pull 8 frames and check the distance covered against time (a car driving
    away is small by 1 s, tiny by 2 s, a speck by the end). For an "already moving" start,
    stack the road strip from frames 0, 4, 8 and 12: identical lane dashes are a standing
    start (L0008).
15. **A beat shorter than the sheet's stride needs frames, not a sheet.** `frames --n 8`
    on a 10 s clip samples every 1.4 s and cannot see a 0.4 s action. Fetch the file
    (`thumb --size file`), tile the frames around the beat, and crop to the part under
    judgement before marking either way (L0009).
16. **Check a take's real size from the file**, never from the params: params are what
    was asked for, not what the workflow rendered (L0010).

## Rung gates: what each rung can judge

The ladder (`iteration.md`) renders the same shot three times at rising cost. Each rung
answers different questions, and a pass on one rung is a pass on **that rung's axes only**.
The mark on a draft says which rung it is ("draft pass").

| axis | draft (quarter, short) | hold (quarter, full length) | full size |
|---|---|---|---|
| spec: size, angle, headroom, lead room | **decide here** | confirm | confirm (they drift a little) |
| count, sides, screen direction | **decide here** | every sampled frame | zoom the occupants: who is at the wheel in a wide |
| the action and the beat (does the right thing happen, the right way round) | **decide here** | **decide here**: does it hold, or go static then jump | confirm |
| movement (camera vs subject) | rough | **decide here** | confirm |
| identity | in the rough: the right person, the right build | drift across the clip | **decide here**: the face at full resolution, every frame |
| wardrobe, props, set dressing | the large pieces | persistence: nothing appears, vanishes or multiplies | **decide here**: small pieces, from behind, at the frame edge |
| hands and fingers | cannot judge (too small) | cannot judge | **decide here**: count fingers on every raised hand |
| text, labels, screens | cannot judge | cannot judge | **decide here** |
| lip sync, the read | cannot judge by eye | words, voice and stress with the `audio` tool | **decide here**, and still the user's ear |
| edges, halos, texture, colour blow-out | cannot judge | cannot judge | **decide here** |

Three rules follow:

- **A draft is never failed for what a draft cannot show**, and never passed for it either.
  Soft faces and mushy hands at quarter size are the rung, not the take.
- **A full-size render is a new take, not a bigger copy.** The same seed at full steps keeps
  the composition and lets the details drift. Run the whole check again, and then the
  full-size column: what was too small to read before (L0013).
- **Climb only on a pass of the rung you are on.** A draft that misses its spec is fixed at
  draft cost. Taking a wrong-size shot to full size to "see it properly" spends the
  expensive render on a question the cheap one already answered.

Where the workflow has no cheap rung (a partner API node: `quarter` is a no-op), every take
is a full spend and gets the full-size column; size the attempt by duration instead.

## Failure modes

Look for each of these on every take. Name the one you found in the note.

- **Identity drift or swap**: the face, hair, or build wanders from the bound
  plate; in a group, two people trade features. Crossing, airborne, and
  occluding beats are the worst swap risk; compare each subject at takeoff
  and landing, and check subject order across the clip.
- **Scale**: a prop or a person at the wrong size relative to the scene. Scale
  comes from the bound plate's apparent size, not from words.
- **Hands and anatomy**: finger count, phantom limbs, extra arms from the
  frame edge, a joint bending wrong.
- **Morphing**: an object changing shape or kind mid-clip; a sealed box that
  opens; one straw that becomes three.
- **Static or motion progression**: minimal motion, motion that starts late
  and crams into the last frames, an internal dissolve or cut.
- **Background rigidity**: fixed features that move, furniture that relocates,
  parallax that breaks during depth travel.
- **Count and cloning**: extra figures behind the principals, a duplicated
  subject, a missing one.
- **Text**: hallucinated lettering, garbled labels, a wrong product name.
- **Off-frame wardrobe migration**: a garment named in the prompt but out of
  frame on the plate gets pulled into frame or onto the wrong person. Leave
  out-of-frame garments undescribed.
- **Set additions**: something the set never had appears mid-clip (a TV on
  a wall, a colored wash flooding the frame). Compare the walls and the light
  in the last frame to the first.
- **Impossible props**: a phone whose back shows a screen or video, a second
  phone, food that changes basket. A phone has one screen, on its front.
- **Beat reversal**: the action resolves the opposite way (the hand that
  should be stopped escapes with the wing). The beat is an axis; a clean clip
  that tells the wrong joke fails.
- **Stale output**: a done generation whose take is identical to the previous
  take. A reroll that changed nothing is a failed generation, not a pass;
  check the seed in `history` and say so in the note.

## From the verdict to the next move

The verdict names the axis that failed; the axis picks the fix. This is the short form of
`iteration.md` ("Reseed vs reprompt vs rebind vs reframe"), keyed the way the note is.

| what failed | first move | if it fails the same way twice |
|---|---|---|
| size, headroom, lead room | restate the size as the first words of the prompt; remove any noun the crop does not show (shoes on a waist-up) | bind a pose or framing plate that already has the size; crop a copy only if the user asks |
| angle, facing | state camera height and facing first; say what the camera can and cannot see | derive the view from the nearest view you already have (a plate at that angle) |
| screen direction, sides | lock sides by wardrobe, not name ("on the LEFT, the man in the blue hoodie") | check the start still and the plate: a swap in every seed lives in the reference |
| eyeline | name the look by frame direction; never name an off-screen target | restage the start frame from the scene's map; never mirror without checking the master |
| movement | say whether the camera or the subject moves, and anchor the start of the move | regenerate the start frame so it supports the move |
| count, clones, extras | count lock at the head of the prompt; remove every mention of a person not in frame | reframe to fewer people |
| identity | check the binding first; a close portrait beats a wide take as the reference | demote or unbind a bound clip; fix the plate |
| action wrong way round, beat reversal | reseed once | rewrite the action as a held state with a time range and a visible test |
| static, late motion | name the visible change and a deadline | a start frame already in motion (hot start) |
| hands, text, small detail (full size only) | reroll once on a new seed | reframe so the detail is larger, or out of frame |
| anything present in every seed | stop rolling: look at the start still and the plates (L0014) | fix it in the still's bin, then redo the clip |

One axis per attempt, and the note's `changed:` line says which.

## Audio QC

You cannot hear, but you can measure, and the note says what was measured. The
`audio` tool (`tools`, read `thm-tools/audio/GUIDE.md` once) replaces the old
"audio not checked (I cannot hear)" line. On a dialogue take, in this order:

1. **The words.** `tool audio transcribe <media> --expect "<the line>"`, with the
   line taken from the take's own recipe (`recipe <media>`), never from the bin's
   current prompt. `wer == 0` is "line correct"; a contraction or filler difference
   under 0.15 is still the line, say so. A run of `extra` words is the model
   speaking direction text or gibberish; `missing` words are a dropped line. A
   `low_confidence` word that "matches" is not proof: run `--model medium` as the
   second opinion before failing or passing on the words alone.
2. **The voice.** `tool audio voice <media> --ref <the character's reference take>
   --window s0:s1` with the line's `start_s:end_s` from step 1 (a two-shot has both
   voices in it). The reference is the take the user approved for that character,
   spoken, not shouted, recorded as a project rule (`add_project_rule
   kind=continuity "Tommy's voice: m_5ee6436e"`) the first time. Same voice >= 0.75;
   another render of the character 0.50-0.75 (the drift the user hears as an
   inconsistent accent or timbre: report the number, compare the bin's takes
   against each other); another voice < 0.45. The margin to the other character
   names the speaker: the words can be right and the speaker wrong.
3. **The stress**, when the prompt marks one in CAPS (`filmmaking.md`):
   `tool audio emphasis <media> --expect "you know what YOU can do"`. Trust it only
   on a take whose words matched in step 1. `stress_matches` with a margin over
   0.8 is clear; under 0.5 say "stress shared between X and Y".
4. **The levels.** `tool audio levels <media>`: clicks and pops with their times,
   stray bursts at the head or tail, a hot peak. No flags and a voice P90 in the
   project's usual band is "levels fine".

On a long export, transcribe the dialogue window, not the whole file: a minute or more with
long silences comes back as garbage, which is not a missing line (L0057). Never say a line
cannot be checked before running `transcribe` and `voice` on it; on a window of a word or two
the score is weak, so go by the margin between the voices and say that it is weak (L0058).

The note states what was measured and the correction, in one line each:

```
audio:   line correct (WER 0); voice matches Tommy 0.81 (Dev 0.42); stress landed on
         "what", not "YOU" (margin 0.9): re-render with the stress cue moved; levels fine
```

What remains a **please listen** judgment, named as such in the note: sarcasm,
warmth, naturalness, whether the pause is right, lip sync, and whether the
accent is the one the user wants. A take whose words, voice and stress measure
right and whose read you cannot vouch for is `in_progress` with "please listen:
delivery" open, not a pass. A clip with no dialogue still gets `levels`.

## Honest limits

- You cannot hear. The audio tool tells you the words, the speaker, the stressed
  word and the levels (above); it cannot tell you whether the read is good or
  the lips match. On any audio-bearing clip the note carries the measurements
  and names what is left for the user's ear. Do not auto-pass a clip whose
  primary output is dialogue on picture alone.
- Do not re-read the same image on uncertainty. A second and third read of
  one still has never resolved a question the user could answer in one line.
  Ask what to look for instead.
- A verdict you are unsure of is `in_progress` with the doubt named, not a
  pass with a hedge.

## The note

`mark_take --note` is what `history --bin <id>` shows beside the take. Write
it for the next session, which will have the note and the thumbnail and
nothing else. Template, one line each:

```
spec:    <each field of the shot's spec that you tested, with its number: ok, or FAIL and what it was>
changed: <what changed since the previous take: prompt clause, seed, reference, framing>
fixed:   <what that change repaired>
broke:   <what it regressed, or none>
open:    <what is still wrong or unverified, including "please listen" items>
audio:   <words / voice / stress / levels as measured, and the correction, when the take has sound>
```

```
spec:    medium ok (head 0.28); eye level ok; Sally left, Jim right ok; eyeline FAIL (to the
         lens, wanted off right); static ok; 2 of 2 people; draft pass on framing only
```

The `spec:` line is what makes the mark a measurement, and it names the rung ("draft
pass") so nobody reads a quarter-size pass as a finished take. The `changed:` line is
the one history cannot give you: it diffs the prompt for you, but it
does not know why you changed it or what you were trying to fix. A note that
says only "hands better" tells the next session nothing about the seed, the
reference, or the still-open count problem.

## When a take teaches you something

Most takes teach nothing new: the recipe said what would happen and it did. File a lesson
(`lesson add`, SKILL.md "What a take taught you") when, and only when, one of these is true
of the take you just marked:

- the `fixed:` line names a cause that is not in the model's recipe or in these files;
- the `broke:` line contradicts a rule you were following;
- the same failure has now survived two different fixes, and you know which reference or
  clause it lives in;
- the user corrected a verdict of yours and the correction is a rule ("a speed shot needs a
  distance check"), not a taste.

And `lesson again <id>` when a lesson already in the log just happened again on another
take: that is how a hunch becomes proven. A lesson is one sentence of what you saw and one
sentence of the rule, with the takes as evidence; the axis is the field of the spec it is
about, or `identity`, `motion`, `look`, `audio`, `prompt`, `workflow`, `process`.

## Cost rules

- **Batch reads in one turn.** Fetch every thumbnail you intend to judge, then
  judge them, rather than one read per turn.
- **Verdicts, not images, from subagents.** When a batch is big enough to
  delegate, the subagent reads the thumbnails and returns status plus note
  text; the parent never holds the images. Delegate a run of bins, not one
  image.
- **Log each verdict immediately.** `mark_take` as soon as you decide. Do not
  accumulate verdicts in conversation and write them at the end.
- **Do not hold a run's images open to compare take 1 against take 40.** Judge
  each take against its bound references and its own history entry, mark it,
  and let the image fall out of context. `history --bin <id>` is the
  comparison surface; the images are not.
- Use `grid` for triage and reach for `detail` only on the takes that survive
  it. Reach for `file` only when resolution is the question.
