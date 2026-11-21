# Filmmaking: shot grammar for generated clips

The clips are 2-6 seconds and each is one shot. A story beat is not "a clip where X happens";
it is a shot size, a camera position and one action, chosen so the viewer learns what the beat
needs them to know. This file is the grammar. Use it before every `propose-shots` card and
before titling any shot: the one-liner on the card names the size, the angle and what the
viewer sees, not just what the character does. (The title is a few words for the beat, "he
agrees"; the server numbers the shot, and the title never carries a number.)

The grammar is written as a **shot spec**: a handful of fields, each with a small set of
values and a test you can run on a frame. The same spec is used three times: it is what the
card's one-liner says, it is the opening of the prompt, and it is what QC checks the take
against (`qc.md`, "The spec check"). A shot with no spec cannot fail QC on framing, which
means it cannot pass either.

## The shot spec

| field | values | the test on a frame |
|---|---|---|
| **size** | ECU, CU, MCU, MS, MLS, FS, LS, ELS (table below) | where the frame cuts the body; head height as a fraction of frame height |
| **angle** | height: eye, low, high, overhead, dutch. facing: front, three-quarter front, profile, three-quarter back, back | where the horizon sits against the subject; how much of the far cheek shows |
| **headroom** | tight, standard, loose | gap from the top of the head to the top of the frame, as a fraction of frame height |
| **lead room** | with the look, against the look, centred | which side of the subject has more empty frame |
| **screen direction** | per character: frame left / frame right; per mover: left-to-right, right-to-left, toward, away | each named person on their side; the mover's nose and travel pointing the stated way |
| **eyeline** | to lens, off left, off right, down, up, at a named person in frame | where the eyes point, by frame direction |
| **movement** | static, pan, tilt, push in, pull back, track, orbit, handheld | does the background shift against the frame, and which way |
| **count** | how many people, and what must be single (one phone, one wheel) | counted in every sampled frame |

Not every shot sets every field. Every shot sets **size, angle, count and movement**; a
shot with a face in it also sets **eyeline** and **headroom**; a shot in a scene with two
people or a moving vehicle also sets **screen direction**.

### Size: where the frame cuts, and how tall the head is

Size is defined by where the bottom of the frame cuts a standing or seated person. The head
fraction is the same definition as a number, for a tool or a ruler held to the thumbnail:
measure chin to the top of the skull (hair not included) and divide by the frame height. It
holds for wide and vertical frames alike, because the cut line fixes the vertical extent.

| size | name | the frame cuts at | head / frame height | says |
|---|---|---|---|---|
| ECU | extreme close-up | inside the face: eyes, a mouth, a hand on a key | over 1.0 (the head does not fit) | one detail, nothing else exists |
| CU | close-up | collarbone or the top of the shoulders | 0.55 to 0.85 | one face, one feeling |
| MCU | medium close-up | mid-chest, at the armpits | 0.38 to 0.50 | a face that can still gesture; the talking-head size |
| MS | medium | the waist or just below the belt | 0.24 to 0.33 | body language, hands, two people in relation |
| MLS | medium long (cowboy) | mid-thigh to the knee | 0.16 to 0.21 | a person and what they carry at the hip |
| FS | full | below the feet, small margin above the head | 0.10 to 0.13 | the whole body: a dance move, wardrobe, a stance |
| LS | long / wide | the whole body with clear room around it | 0.04 to 0.09 | who is where; the place and the person together |
| ELS | extreme long | the figure is small in the place | under 0.04 | the place; scale; a journey |

- The bands leave gaps on purpose. A head at 0.35 is neither MS nor MCU: it is a shot that
  will cut badly against either. Aim for the middle of a band.
- **"Wide" in a prompt is LS**; "full body" is FS; "waist-up" is MS; "chest-up" is MCU.
  Use the plain words in the one-liner and the prompt, and the code in your notes.
- **Insert**: an ECU or CU of a thing, not a face (the key, the wheel, the hand on the
  door). **Two-shot / three-shot**: the count, at whatever size holds them (usually MS).
  **OTS** (over the shoulder): a MCU or CU of one person past the soft shoulder of another,
  who takes a quarter to a third of the frame width on the near side. **POV**: what a
  character sees, from where their eyes are.
- **The 30-degree rule.** Two consecutive shots of the same subject must differ by at least
  two size steps (MS to CU, not MS to MCU) or by 30 degrees of camera angle. Less than that
  reads as a jump cut, a mistake. Check it across every adjacent pair in a sequence.

### Angle: camera height and facing

Height, read from the horizon (or any true horizontal: a table edge far away, a floor line):

- **eye level**: the horizon crosses the frame at the subject's eyes. A standing adult and a
  seated one each have their own eye level; "eye level" is the subject's.
- **low**: the camera is below the eyes looking up. The horizon sits at the chest or lower
  (or leaves the bottom of the frame); you see under the chin and the ceiling or sky.
  Makes the subject large, strong, threatening.
- **high**: the camera is above the eyes looking down. The horizon is above the head (or
  leaves the top); you see the top of the head, shoulders and the floor. Makes the subject
  small, watched, vulnerable.
- **overhead**: straight down. No horizon; the floor is the background.
- **dutch**: the horizon is tilted more than about 5 degrees. Unease. Never by accident.

Facing, read from the face: **front** (both ears or both cheeks equal), **three-quarter
front** (both eyes visible, the far cheek narrow, the nose inside the cheek line),
**profile** (one eye, the nose breaks the outline), **three-quarter back** (the cheek and
jaw, no eye), **back**. The readable-face facings are front and three-quarter front.

### Headroom and where the eyes sit

Headroom is the gap between the top of the head and the top of the frame, over the frame
height.

| size | standard headroom | eyes sit at (from the top) |
|---|---|---|
| CU | 0 to 0.06 (the top of the hair may be cut; the chin never) | 0.33 to 0.42 |
| MCU | 0.05 to 0.10 | 0.30 to 0.38 |
| MS | 0.07 to 0.14 | 0.20 to 0.30 |
| MLS, FS | 0.05 to 0.12 | n/a (place the figure, not the eyes) |

**tight** is below the band, **loose** is above it. Headroom over 0.20 on a MS or closer
reads as an operator's mistake: the person is sinking out of the frame. The eyes on or near
the upper third line is the same rule from the other side. When a prompt names shoes or the
floor on a waist-up shot the model pulls back and the headroom goes loose: leave out what
the crop does not show.

### Lead room

A person looking or moving to one side gets more empty frame on that side than behind them.
Test: the centre of the face sits between 0.30 and 0.45 of the frame width measured from the
edge **behind** them. **With the look** is that. **Against the look** (the face near the edge
it looks at, empty frame behind) is a choice that says trapped or about to be surprised:
name it in the spec or it is a failure. **Centred** is for a look to the lens.

### The line, screen direction, eyelines

Once two people (or a car and the road) are set up, the camera stays on one side of the line
between them, so left stays left across cuts. The driver on the left of frame stays on the
left in every shot of the pair; the car travelling right keeps travelling right. Crossing the
line makes people seem to swap seats and cars seem to turn around. In generated clips the
line is decided by the prompt: state which side each character is on ("Sally on frame
left at the wheel, Jim on frame right") and keep it the same in every bin of the sequence,
and state the car's direction of travel.

The tests, per scene:

- **Sides**: write one line for the scene, "A frame left, B frame right, travel left to
  right", and check every shot of the scene against it. In a single, the person keeps the
  side of frame they look *from*: A, who is frame left in the two-shot, looks off right in
  her single; B looks off left in his.
- **Eyeline match**: when A looks at B in one shot and we cut to B, B is looking back along
  the same line. A looks off right, B looks off left. Two singles that both look off right
  are two people looking at a third thing.
- **Eyeline height**: a seated person looking at a standing one looks up; the reverse looks
  down. Match the tilt across the cut.
- **The master sets the line.** Judge every single against the master two-shot of that
  scene, not against the previous single. Two close-ups shot from inside a car can face the
  same screen direction and still hold the line; do not mirror a take to "fix" an eyeline
  without checking the master. Mirroring also moves the room to the wrong side (L0002).
- A scene with a fixed set gets a **map**: a top-down sketch with the line, the camera
  spots, and which wall the door and the window are on. Where a project has a room-map bin,
  read it before staging or restaging any shot of that room (L0003).
- A close-up of a face has to look somewhere: name it by frame direction ("looking off
  frame right", "straight down the lens"). Never name an off-screen person or object as the
  target of the look: the model draws it into the frame (L0001).

### Movement

Move the camera for a reason: to follow, to reveal, to push in on a feeling, to pull back to
show the consequence. A static camera is not a failure; most intros and most reactions are
still. Name the move and its motivation in the one-liner: "slow push in on her face as she
realises", "tracking alongside the car, keeping pace", "hood mount, the road coming at us".
Two moves in one 4 s clip is one too many. A move that starts in the first frame needs the
subject already in motion (see hot starts); a move that starts from rest spends the first
second getting going.

The test separates the camera from the subject. Pick a fixed background anchor (a door
frame, a horizon, a light panel) in the first and last sampled frames:

- **static**: the anchor is in the same place. The subject may move.
- **pan / tilt**: the anchor slides sideways / vertically and keeps its size.
- **push in / pull back**: the anchor grows / shrinks, and so does everything else.
- **track**: the camera travels with a moving subject; the subject holds its place and size
  in the frame while the background streams past.
- **orbit**: the background slides one way behind a subject that holds its place and turns.
- **handheld**: small restless drift of the anchor, no net travel.

A subject that shrinks while the anchor holds its size walked away; the camera did not pull
back. Say which one moves in the prompt, and check which one moved.

### Scale: people against things

Scale is checked against things of known size in the frame, never against words. For a
standing adult (about 7.5 heads tall):

- a door is a little taller than they are: the head reaches about 0.85 of the opening;
- a kitchen counter or bar is at the hip: about 0.55 of their height; a table is mid-thigh,
  about 0.43; a chair seat is at the knee, about 0.27;
- a saloon car's roof is at the chest to the shoulder; a seated driver's head fills about
  two thirds of the side window's height;
- a hand is about as long as the face is tall; a phone is a hand long.

A person whose head clears the door frame, a bottle the length of a forearm, a straw as
thick as a fence post: each is a scale failure, and each comes from the reference plate's
apparent size (`prompting.md`, "References and identity"), not from the prompt's adjectives.

### The spec in words: the one-liner

The card's one-liner and the prompt's opening say the spec in plain words, in this order:
**size, angle, who is where in frame, where they look, what the camera does, then the one
action.** No codes: the user reads it.

```
Medium two-shot through the windshield, eye level: Sally frame left at the wheel looking
right at Jim, Jim frame right looking ahead; locked camera. She laughs and floors it.
```

From that line QC knows what to test: MS, eye level, front, two people, Sally left, her
eyeline off right, static. Write the line so every one of those is recoverable from it, and
put it in the item's `description`: `bin <id>` hands it back at QC time, long after the
session that wrote it has ended. A retake that changes the framing changes the description
first.

## Introducing a character

The intro shot is the one the audience uses to recognise the character for the rest of the
piece. It has to give them a clear look:

- **face readable**: front or three-quarter, eyes visible, nothing between the lens and the face;
- **medium or close**: waist-up or tighter; a wide shot introduces a place, not a person;
- **held**: the character is in frame from the first frame, the camera is still or on a slow
  push-in, and the shot lasts long enough to read (2 s minimum on the face);
- **one thing to learn**: what they wear, what they carry, how they stand -- the detail the
  story will use.

Never introduce a character by an entrance from the frame edge, from behind, in silhouette,
in a wide, or mid-action with the face turned away. Those are fine *after* the intro; as the
intro they leave the viewer not knowing who they saw. "She walks in from the side" is a
blocking note, not an introduction. If the beat is "we meet Sally", the shot is Sally, front
three-quarter, medium, still, looking at or past the lens, and the prompt says so.

How to prompt it: name the size and angle first ("medium shot, front three-quarter, eye
level, static camera"), then the character by handle, then the one detail, then the light.
Keep the action tiny (a breath, a turn of the head toward camera) so the face stays readable.

**Spec**: size MS, MCU or CU; angle eye, front or three-quarter front; movement static or a
slow push in; count 1; eyeline to lens or just past it; headroom standard.

## Establishing where we are

Before the audience can follow action they need the space: the place, the time of day, where
the people are in it. One wide shot does it -- the car on the road with the landscape around
it, the room with the bed in it. It goes first in a sequence, or right after the intro, and
again whenever the location changes. Plates (empty locations) are establishing shots with
nobody in them yet; a plate with a person in it at true scale is also an establishing shot.

How to prompt it: "wide shot", the whole subject in frame with room around it, horizon level,
the light stated; no faces need reading here.

**Spec**: size LS or ELS; angle eye or high, horizon level; movement static or one slow
move; count as the scene has it; scale checked against a door, a car or a counter.

## Coverage: what each size says

- **Wide (LS)**: geography, scale, who is where. Emotion is small.
- **Medium (MS)**: body language, what hands do, two people in relation. The workhorse.
- **Close-up (CU)**: one face, one feeling. Cut to it at the moment that matters.
- **Insert / detail**: the thing itself (the key, the wheel, the hand on the door). Explains
  an action without a face.
- **Over-the-shoulder (OTS)**: one person's view of the other; who is being addressed.
- **Point of view (POV)**: what the character sees, from where they are. Puts the viewer
  inside them. Hood mounts and dash cams are near-POV.
- **Reaction**: a face responding to what just happened. A beat with two people usually needs
  the action and the reaction as two shots, not one.

A beat is covered when the viewer can tell where it happens (wide), what happens (medium or
insert) and how it lands (close-up or reaction). Not every beat needs all three; every beat
needs at least the size that carries its information.

**Spec**: the sizes of a beat's shots step by two or more between neighbours (the 30-degree
rule); singles are built as push-ins on the master so sides, light and blur match.

## Beat to shot: setup, turn, payoff

Every story beat has a shape: the state before, the change, the state after. Shot-list it
as:

1. **setup** -- who and where (wide or medium, the line established);
2. **turn** -- the action or decision, on the person doing it (medium, insert or POV);
3. **payoff** -- what it did, on the person it did it to (close-up or reaction).

One action per clip. "She walks up, moves him aside and gets in" is three clips or one clip
that only shows the last of them with the others implied. Choose, and say which.

## Continuity across clips

Each bin renders on its own, so continuity is the recipe's job. Before a sequence card,
write down and keep identical in every prompt: wardrobe per character (the same words), the
props they hold, which seat and which side of frame, the direction of travel, the time of
day and the light, the weather, the state of things that changed (the door that was opened
stays open). Reference bindings carry the look; the prompt carries the state. When a beat
changes something (she is now driving), every later prompt states the new state.

A direction like "the other way" or "going back" can mean the route in the story or the
screen direction of the shot. When it could be either, say in the post before rendering
which reading you are taking and the screen direction it gives, so it can be corrected
before the spend (L0066).

A frame also has to keep the **scene's facts**, whatever its size: both people still in the
car in the single, the car moving if the beat is at speed, the speaker looking at the other
person, the camera where the master put it. A close-up that puts one person alone in a
one-seat parked car has lost the scene, however good the face is (L0005).

**Spec**: screen direction and count are scene-wide, written once and checked on every shot;
wardrobe, props and seats are checked item by item against the established takes (`qc.md`,
Method 12).

## Hot starts and pacing

A clip that must begin at full energy starts from a keyframe that already has it: the car
at speed, the mouth already open, the hair already blown. Prompt the first frame as the
middle of the action ("already at speed", "mid-scream", "the door already swinging"), never
the beginning of it. A 4 s clip holds one action and one reaction at most; a 2 s clip holds
one. Longer clips are for a move that needs the time (a slow reveal), not for more events.

"Faster" is answered in the prompt first: a shorter clip with brisker action written in, at
natural speed. A sped-up file is the fallback, on any video model, and never the first move.
Once two prompted attempts have failed you may offer a pitch-preserving speed remap of the
take, 1.2x at most (1.3x read as fast motion); in auto you may apply it yourself, and say on
the take that it is a remap (L0004).

## Dialogue lines: mark the stress in CAPS

A spoken line in a prompt carries its intended stress as one word (rarely two) in
CAPS, the rest in ordinary case: `says <d>[English] You know what YOU can do.</d>`.
Write it that way in every dialogue prompt, even when the stress seems obvious,
for two reasons. The model reads the cue, and the stressed word is where a line's
meaning turns ("YOU can do" is a dare, "you can DO" is a boast). And the audio
tool's `emphasis` verb checks the take against exactly that word: a line with no
CAPS word has nothing to be checked against, and a line whose stress landed
elsewhere is a re-render with the cue moved, not a shrug. Keep proper nouns and
initialisms out of the convention (`I`, `TV`, `OK` are not stress); when a line
needs two stressed words, give each its own clause.

A dialogue shot is MCU or tighter: at a full-body size the face is too small for the lips
to read as speaking.

## The checklist before a shots card

For every item, the spec is filled and said in the one-liner: size named; angle and camera
named; who is in frame and on which side; where each face looks, by frame direction; what
the viewer must be able to read (a face, a hand, the road); one action; the state that
carries over from the last beat; the reference it starts from. Then across the batch:

- an intro has a readable face and a still camera;
- a beat with two people has a reaction;
- neighbouring shots of one subject differ by two size steps or 30 degrees;
- every shot of a scene agrees with the scene's one line of sides and travel;
- a dialogue shot is chest-up or tighter;
- no one-liner names a person or thing that is not meant to be in the frame.

## Two people in a car (researched for project-x)

Standard coverage, from the outside in: the two-shot through the windshield from a hood
mount; a single on each person through their own side window; French overs from the back
seat; a rear two-shot from the back seat. In a car there are only mediums and close-ups.
A **French over** is the over-the-shoulder for two people facing the same way: the camera
sits behind them and shoots over the INSIDE shoulder (the one nearer the other person) onto
the other's face as they turn toward each other. It is the natural single for car dialogue
because nobody can stand in front of the actors. Always name which seat each person is in:
in a left-hand-drive car the driver is in the left seat, so a French over onto the driver
is shot over the passenger's left shoulder, with the driver on the left of frame.

Seen from the front through the windshield, a left-hand-drive car's driver is on the
viewer's right. Check the seat in a front view before trusting a side view (L0006).

Before any shot at a vehicle, a get-in included, work out each person's side from the nose
direction and the drive side, and match it on both sides of the cut (L0041).
