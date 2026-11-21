# Prompting: what holds on every model

Prompt and reference craft that does not depend on which model renders it: how to describe a
frame, how to describe motion, how references carry identity and scale, how LoRAs behave.
What one model wants on top of this is in `../recipes/<model>.md` (`guide <workflow>` names
the file).

Terms: a bin is a recipe (workflow, prompt, negative, references, loras, length_s) plus a
gallery; renders land as numbered takes. References are bound by media id and addressed in
the prompt by handle (`@mara.png`, `@mara.png.2`). On a video workflow that takes them,
reference position 1 is the start frame and position 2 the end frame.

Every prompt opens with the shot's spec in words: size, angle, who is where, where they
look, what the camera does (`filmmaking.md`, "The spec in words"). The rules below are
about everything after that opening.

## Image prompts

- Describe what one frame shows, not what the subject means to do: `medium shot of person seated in chair, hands gripping armrests, body tensed forward`, never `person preparing to stand up`.
- Spell out anatomy, never pose labels: `left leg lifted off ground reaching forward, right foot planted bearing weight, torso pitched forward, slight motion blur on limbs`, never `mid-stride`. If a reader cannot sketch the pose from the text, add detail until they can.
- Structure: `[frame direction] + [subject @handle] + [explicit body position] + [key details]`; frame direction first (wide, medium, close up, low angle, high angle, side view, from behind).
- The still is the highest-fidelity moment: faces, readable labels, hands on objects, hero poses go in the image bin; a video push-in never reaches a label the still does not already show.
- Every prompt stands alone: no `as before`, `same as`, `still holding it`, `then`, or references to another bin; name the subject, object, place and visible state in this field.
- Bind every subject to a handle and pair the handle with a visible distinguisher: `green dino @spino.png`, `blue t-rex @rex.png`; never `lead subject` or `both subjects`.
- Parenthetical spatial blocking after the handle mention fixes impossible geometry: `woman shopper @mara.png stands (directly in front of the shelf @shelf.png) which contains several rows of product @lotion.png`.
- Name every human individually with a compact full outfit (top, bottoms, footwear, leg-level items); collective references (`the other people`, `the other four dancers`) spawn extra or wrong people, even for small soft-focus background figures.
- Group roster lock: open with `((exactly five dancers and no one else, five different people, one each and no repeats, no duplicates, no bystander))`, put the featured subject FIRST, name the rest in a tight formation (`in a line, left to right: ...`), never `scattered across`.
- Count emphasis alone does not stop hybrids; add garment-level exclusions: `((no yellow tee on anyone standing, no thigh-high socks on anyone standing))`.
- Describe only what the crop shows; an off-frame garment named in a waist-up prompt migrates onto a visible limb (thigh-high socks became striped sleeves). When a reveal is possible, describe the off-frame wardrobe correctly instead.
- Naming footwear pulls the camera back to reveal it; on a three-quarter crop choose correct shoes over the exact crop (barefoot is a hard failure, a wider frame is a soft one).
- Scale is proportion, not distance: `(((She is at correct human proportion to the doorways, windows, steps and furniture around her)))`; a distance phrasing (`small in the frame`) destroys the pose.
- Describe geometry, never a coverage noun: `two-shot facing each other` forces a face-to-face render through any framing text; delete the noun and write `a LOW WIDE from chest height with the tabletop dominating`.
- Eyes-cropped framing is impossible on a wide; cut the frame entirely below the faces instead: `the top edge of the frame crosses their chests so their HEADS ARE ENTIRELY ABOVE THE TOP EDGE; we see torsos, arms, hands, the tabletop, chairs and floor only`.
- A bound pose reference owns the framing: tag each pose plate full / three-quarter / close by eye, write `(((match the crop and camera distance of @pose.png exactly))) -- do not pull back to show more than @pose.png shows`, and never add a competing crop directive, `is standing`, or `natural relaxed pose`.
- A pose plate carries no gesture: append its one-line gesture description (` - both arms raised above the head, chin lifted`) or the gesture vanishes (0/3 without, 3/3 with).
- A still used as a video start frame is staged at the BEFORE state: `puck held a few inches away, not yet attached, clearly separate from the phone`, never the completed action.
- A still for a motion beat is frozen mid-action: hind legs extended, body pitched forward, motion blur, dust; a calm standing still cannot lead into a sprint.
- Two subjects side by side facing forward render facing each other; frame same-direction pairs as a low three-quarter REAR tracking view with `backs to camera / running away to the right` and anti-face-each-other negatives.
- To show a graphic on a screen, bind the graphic as a reference and write `the phone screen clearly displays the app interface exactly as shown in @app.png`, plus `turned SCREEN-SIDE FLAT toward the camera, only the glass front visible`; never composite by hand.
- Placeholder marker: render a location plate with a small chromatically loud object at the target spot (a red soda can, a red card sized to the artwork), then in the composite bin write `positioned exactly where the red can was (the red can is removed and completely gone)`.
- Skin finish: positive `matte natural skin finish`; negatives `oily skin, skin shine, dewy highlight, specular highlight`.
- Product stills: name a fictional brand, bottle type, color and label; negatives `gibberish text, nonsense letters, illegible logo, blurry text, real brand names, wrong bottle type`; readable labels are not guaranteed, say so.
- Anatomy negatives when limbs split: `extra arms, third arm, disembodied hand, phantom limb from frame edge, duplicate person, second person`; and stack the positionally specific version inline in the positive text: `left arm must NOT reach toward camera, no left hand at bottom-right corner, no second hand`.
- Avoid industry nicknames and metaphors (`nodding-donkey` rendered a horse sculpture) and avoid `reference photograph, plain neutral background` unless a studio product still is wanted.
- A side view with nothing in it that reads backwards can be mirrored to fix its direction; never a two-shot (the people swap) and never a frame with text (L0024).

## Video prompts

- Describe what happens during the clip: motion, transformation, camera. Never frozen pose text, never character or location prose the references already carry.
- The video model has no memory, motivation or story position; write sequential present-tense literal description (`First he does X. When he stops, she does Y.`), body-part-level moves, and translate every concept into what bodies, faces and camera visibly do. Longer literal prompts outperform terse ones.
- Banned: relational verbs (`she answers with`, `trades hits`), concept labels (`button ending`, `the finale`, `hero-shot style`), and temporal words (`final`, `landed`, `ending`, `button`) which leak end-state into the whole clip.
- Category adjectives get defaulted: `colored smoke` renders white; write `thick magenta and teal smoke`.
- Prefer literal over metaphor and stack the negation of the likely misread inside the positive text: `brief dim-bright flicker in the overhead light, no flame, no fire` (the simile `like an aging flash unit` produced fire).
- Name the visible change, not just the verb: `each stride visibly advancing him closer to the camera` (bare `walks toward camera` came back near-static).
- Moving a prompt to a model with no negative field: do not fold the old negative list into the description as a "none of these appear" line. State only the wanted state, positively, and keep the model's mandated tail; a closing list of unwanted things (white straw, spill, drip) made exactly those appear (L0061).
- Name a direction for every significant motion (falls, spins, throws, turns), relative to the start frame's orientation, or the model invents one.
- Name the end state for any motion that must land (fall, jump, spin, sit-down, arrival); pair end state with direction for any rotation, and prefer single-axis motion over flips and inversions.
- Use positive per-frame invariants, not negations: `in every frame the subject stays airborne, feet off the ground` beats `no landing`; restate the invariant inside the ending sentence because drift is worst late.
- Large translation needs a deadline and a ruler: `keeps rising through the first quarter of the clip, her sneakers climbing past the backboard until her feet are far above the others' heads`.
- Persistence clauses for anything that must stay put: `there is only ever ONE straw, nothing multiplies`, `the box STAYS COMPLETELY SEALED and never opens`, `the forks REMAIN IN FRAME for the entire shot`; negate the failure (`two straws, open box, forklift disappearing`) and add `cut, dissolve, cross-fade, scene change, jump cut, new angle` with `ONE single framing for the entire shot`.
- Frame hold: start-only clip, `on-screen for the first two thirds, may exit only in the final third`; start+end clip, `every subject in both anchors stays fully visible inside the frame for the entire clip`; single talking clip, `stays fully in frame the entire clip, keeps the camera on her face, does not turn the phone away`.
- Say whether the CAMERA or the SUBJECT moves: `the camera pulls back and rises away ... the dinosaurs stay in place, growing smaller as the camera pulls away, clearly the camera moving not the dinosaurs walking`; give the in-place subjects active business.
- The landing clause is a claim about the bound end frame; if the end frame is wide, do not write a close-up landing or the model inverts the move. Anchor the START instead: `camera starts at the far side of the room and pushes straight forward, the subject growing larger, never pulling back, never retreating, never rising`.
- Prompts extend the start frame, never contradict it: a floodlights-slam-on beat on an already-lit plate, or true top-down on an oblique plate, makes the model wander or invert; regenerate the start frame to support the beat.
- Restate each subject's identity every clip (ethnicity, skin, hair, full outfit) and add `Every dancer keeps exactly the same face, hair, skin tone and clothing as the first frame for the whole clip`; small-scale subjects lose fine costume detail systematically, so dedicate a clause to that garment: `her arms fully covered by the black-and-white striped sleeves for the whole clip`.
- Group motion: a distinct named move per subject on the same beat (one kicks, one spins, one pops) reads real; perfectly synchronized crews read fake. Duet closers end side by side, never body-overlapped (the occluded face smears).
- Effects need a visible source: `smoke-bomb canisters on the court behind her jet thick opaque magenta smoke that rolls across the court`; never thin, venting, drifting, or synced to a body move; sources wide of every subject. Particles need weight: `coarse heavy powder grit that hang for a beat then fall straight down in streaks, dusting the court floor`.
- Signature prop, set or aerial actions go in the start frame, not prompt text; the video only has to carry them.
- Scripted end-freezes over-hold; give the last beat residual motion (`shoulders keep bouncing while the fist holds`) or accept a second of dead air.
- Near-lens fists spawn props: `hands stay empty and open; she never reaches toward the camera` plus object negatives.
- Scope directives to their layer: still notes (`keep hair out of her face`) go in the image bin, motion notes in the video bin, doctrine in the reusable description.
- Audio motifs: define each recurring sound once as a constant string and reuse it verbatim with only a distance qualifier (`close and loud in the foreground` / `clear and present at working distance` / `thin and far off in the distance`). Wordless film: `There is no music of any kind anywhere in the shot.` positively plus `music, musical score, soundtrack, song, singing, melody, instrumental` and `spoken dialogue, intelligible speech, narration` in the negative.
- Match scope to length_s: 1-2 s single action; 3-4 s full action; 5-6 s chain of actions or a transformation; 7-10 s multiple beats. A beat-count choreography prompt implies a minimum length (8 counts at 120 BPM needs 4 s).
- Strip template lines that name a thing from every shot that does not have it. A prompt that mentions an object, even to keep its paint, can bring it back, and a cast line contradicts a shot with nobody in it (L0038).
- Port a proven beat, not a proven prompt. When a shot moves to another model its beat sheet and QC list carry over and its prompt form does not: rewrite the form for the new model and keep the old take as an alternative (L0039).
- When a take does the thing and then loses it, stop rewording the action. Write the state, the time range it holds for, and what must be visible; an action verb lost to the model's physics on two seeds where the state won first try (L0040).

## References and identity

- Identity without a LoRA is a bin: generate a hero portrait in a bin tagged `character`, select it, and `bind_reference` its selected media into every bin that needs the face; expect minor drift between takes.
- Handles come from the source bin's name; write them into the prompt and after any prompt write re-read `bin <id>` to confirm every `@handle` is bound (the server only warns at render time).
- A location is a bin tagged `location` whose selected media is bound; a product is a bin tagged `character`, its prompt describing only the object (placement belongs in the composite bin's prompt).
- Empty references are the root cause of most "it keeps changing" complaints: audit every bin's reference list before treating drift as a prompting problem; the plate you need often already exists in another bin.
- Prefer an existing real plate or an in-project crop of an approved take over generating a new reference; a generated reference from technical prose fights the model prior.
- Scale comes from the reference's apparent size, not words: a macro product plate produces a fence-post-sized straw in every scene. Bind a scale-anchored plate (a known-size object in frame) and use comparative language (`the same length as the crushed bottles beside it, no thicker than a pencil`) plus negatives for the failure mode and the anchor object.
- Scale dummy plate: an empty location plate gives Klein no human-scale anchor and subjects come out giant. Render the location with one ordinary person in the FOREGROUND, state the relationship (`the fence stands only chest-to-shoulder height next to the person`), bind that plate, add the scale language and a count lock to the composite prompt; the model drops the dummy. Both halves are required.
- Face vs costume conflict: bind two references for one subject (a close portrait and a full-body costume plate) plus the location.
- A close portrait beats a wide take as an identity reference; on H3 the wide take never gave Mike a face, the close portrait did.
- On MiniMax H3, a bin with several good angles of one face is a RefMod, not eight bound stills: build it once (`refmod <bin>`) and bind the one media (see the MiniMax H3 section). Images in the bin that are not the character (a plate, a prop) go into the latent too, so the bin is the dataset: keep it clean.
- Same-spot series: after the first take is approved, erase the subjects from it in a Klein bin (`remove the dancers, keep every structure identical`) to mint a master plate and bind that in every later bin; QC each new still against the previous selected still, not only the plate.
- Camera-travel beats: never bind the sibling anchor's render as the location (it locks the background and the interpolation reads as the subjects moving); bind the location plate and give each anchor its own framing.
- Start+end pairs must share every element (napkin, glass, charger) and the same lighting language; a missing element or a warm end frame over a cool start produces a mid-clip dissolve or a color drift. Compare subject left-to-right order in both anchors before rendering a multi-subject pair; a swapped order becomes an identity morph.
- Two structurally identical bound stills give the interpolation nothing to move toward; vary the binding, not the identity.
- Reference plates get the same limb-count and costume audit as renders; a missing arm in a plate propagates into every bin that binds it.
- QC against the bound media, never the plan, roster constant, or your memory of earlier prompts (the "charcoal puck" was pink in its reference).
- Costume canon comes from the user-named take; majority vote across recent takes amplifies your own earlier mistake.
- Do not pre-pin a value the recipe would inherit; `rebind_reference` swaps the picture and keeps the handle; `recall <media>` restores the exact recipe that made a take (`--generate` renders it again on the same seed).
- Seeds: spread them when exploring (10000, 20000, 30000); consecutive seeds are near-duplicates. Validate a recipe on one instance of each category (pose framing, venue, subject count) before rolling it out; three seeds on one instance measures seed-robustness, not generality.

## LoRAs

- `<lora:name:strength>` tags in the prompt are lifted into `bin.loras`; write the exact on-disk filename including `@safetensors.png` unless the name follows the `_high_noise`/`_low_noise` pair convention.
- Read the LoRA's training captions first and mirror the format: trigger phrase in position 1, the trained caption template (energy adjective, subject detail, background sentence, lighting sentence, trained closers), trained tag combos.
- ONE concrete action sentence inside the trained structure helps; several fight it.
- Style/motion LoRA on every clip of the look; effect LoRA on the ONE bin where the effect occurs, strength 0.75-1.0; never the same semantic on both layers.
- A LoRA imposes its trained material and negatives cannot override it (a blast LoRA renders fire through fire-negatives); for a different material drop the LoRA and use pure prompt language.
- A trained close-camera caption line can drag tempo (`The camera angle is low, focusing on his face and arms` slowed hip-hop takes); anchor close framing with the start frame instead.
- Do not spend prompt budget on a prop for the LoRA to act on; name the location and let the trigger fire.
