# MiniMax H3 (`minimax-h3`)

Workflow names this model has gone by: `minimax_h3`, `minimax_h3_r2v`, `minimax_h3_r2v_enhancer`, `minimax_h3_r2v_export`, `minimax_h3_refmod_build`, `THM-video_minimax_h3_r2v`. The name on disk does not matter: `guide <workflow>` prints `model: minimax-h3` for any graph that drives it, and points here.

General prompt and reference craft is in `../doctrine/prompting.md`; this file is only what is true of this model.

## Shape

What the model takes, and the facts about its workflows that decide what a prompt can do.

Reference-to-video with sound: stills as `<Subject n>` / `<Picture n>`, clips as `<Video n>`, and RefMods (an identity encoded once from a character bin). The workflow carries its own format guide: the six-section form below is the bin prompt, written by you. No node compiles it for you; `recipe --json` shows `prompt_submitted`, check it once per new workflow.

- The prompt is the enhancer's structured form: `subject_definitions` (one `<Subject n> (@handle)` or `<Video n> (@handle)` per reference), `summary`, `retention_analysis` (per subject: `fully_preserved` or `weak_reference` with what is and is not retained), `detailed_description`, `overall_soundscape`, `non_diegetic_music`. Read `guide minimax_h3_r2v_enhancer` before writing one.
- The `detailed_description` ends with the mandated negatives line: `no added cuts, no subtitles, no watermarks, no on-screen or burned-in text`; the app's echo check once refused a rewrite for quoting it, so keep it as the tail, not a heading.
- Ladder: quarter at 3 s to prove the structure, quarter at 5 s, full size at 5 s, then 8 s full size once the beats hold. A full-size take is a new render, so QC it on every axis again.
- **RefMods (identity without `<Picture n>`).** A character bin's images can be encoded once into a RefMod (`refmod <bin>`, or the user's ◈ Build RefMod on the bin screen; whole bin, up to 8 images, so prune first) and bound into a shot with `cmd bind_reference media=<the bin's refmod media id>` -- `bin <id>` prints it. The handle reads `@mara.refmod` and has **no token**: it rewrites to the bin's plain name, and the latent rides the conditioning. Write the subject by name and traits (`<Subject 1> Mara, auburn hair, grey coat...`), never `<Picture n>` for it; the bin's `description` goes in as a prelude line, so keep it a biometric look sheet, not generic beauty words. Up to 8 RefMods per shot (`refmod_slots`), each full identity budget; images and clips still bind beside them. A STALE mark on `bin` means the gallery changed since the build: `refmod` again before relying on it. Voice is not a RefMod here.

## Proven

Held on real takes. A rule from a promotion review carries its lesson id.

- Every subject definition says what is taken from the still and what is not: `From @ed.png only the face and hair; not the dark jacket, not the wood-panel room, not the pointing pose, not the daylight.` Without the exclusion the whole portrait leaks (blue shirt, bottle bass, thumbs-up).
- A bound clip is a pixel source unless declared `weak_reference` with its beats written out in the description; declared that way it re-performs the clip with the subjects' faces. A render of the same length as the clip replays the clip with its original faces (3 s = 2.9 s clip), and a 6 s single-subject clip outweighs any still no matter what the text says: unbind it and write the performance out.
- Describe the lighting of the still positively (`a stage lit by a bright white front key light ... no colored wash`) and forbid the wash in the negatives, or the light drifts red after the first second.
- Faces need `Each face stays sharply resolved, solidly attached to its head, and unmistakably the person from its still at every distance and angle`; a lunge into the lens is capped at `for one quick beat only`.
- Finger work reads only when described per finger and the camera pushes in on the neck (`index, middle, ring and little fingers each pressing their own string on their own fret in turn`); two-hand tapping did not land in two passes.
- **Keyframe-first clips (online-gaming):** bind the shot's own approved keyframe as `<Picture 1>` "the first frame of [Shot 1]" plus the character portraits as `<Subject n>` for faces; summary `[keyframe completion]`. Two-shots carry the line and the side of the counter as a sentence, `Exactly two people in the shot.`, and the per-frame invariants.
- **The soundscape is a prompt too.** `faint game commentary from screens off camera` put a TV on the wall mid-clip. Keep sound lines free of objects you do not want seen, and state the set as unchanging: `The walls stay exactly as in the first frame ... nothing new appears on them. The light stays the same cool blue and warm amber from the first frame to the last, with no colored wash` (a phone's green glow flooded the frame without it).
- **A phone has one screen.** When a character turns a phone toward someone, H3 puts video on the side facing the lens. Keep the screen toward its holder and write the back: `plain solid matte black with a small camera bump, no screen, no light and no image`; the other character leans in to see.
- Say the tap: `at about one second the index finger of his other hand ... comes down and clearly presses the glass in one deliberate tap`; a bare `taps the screen` came back as a man holding a phone.

## Probed

Vendor guidance, or held once: give each one probe take before a batch relies on it.
- Distance: state it second by second (`at one second the car is half its size, at two seconds a car length away`); a subject held near the camera for about two seconds on three seeds whatever the timing said. When it still holds, bind a pose frame pulled from an earlier take that has the action (L0025).
- When seating is swapped in every seed across plates (the passenger at the wheel, five of five), offer a mirrored copy as a card and say that it flips direction and any text (L0026).
- For energy, drop the camera lock, add handheld sway, give each move a direction, and bind the still as a loose reference rather than a first frame; a locked camera and a held prop read static (L0027).
- A speaking shot starts from relaxed, parted lips: a pout in the start still or the prompt overpowers the line. Write the mouth opening and closing with every word for the length of the line, and put the expression after the last word (L0028).
- Beat timing is plain prose away from the quoted lines, never a label in front of one: the label was spoken aloud as part of the line (L0029).
- When replacing part of a six-section prompt, anchor the edit on the section name, never on a shot marker: the marker also appears inside the subject definitions and the splice drops them (L0030).
- With RefMods bound, keep the keyframe fully preserved for place and light, say the shot opens exactly on it, negate plain backdrops, and build a character RefMod only from images of the character alone; otherwise the clip opens on the RefMod's own source pictures (L0031).
- A high-contrast first frame blew drafts out to one saturated colour with speckled fabric three times: ease the frame's saturation and contrast, and keep colour words for the blown hue out of the positive prompt (L0032).
- Reusing a take's audio by binding it as a video reference gives the same voice with different word timing. It is a voice reference, not a paste: say so when presenting, and compare word timings before calling it a copy (L0033).
- To keep a draft's exact read at full size, render a frame-for-frame video edit of the draft, check the mouth crops against it, then put the draft's own audio on it (L0034).
- Build a RefMod only from images of one subject alone. For a scene, bind one identity image per subject and state in each subject line what is taken from it and what is not; a RefMod made of several compositions is replayed as a tour of them (L0059).
- After binding a clip for its voice, compare the picture with the take before it: the look can shift even when the clip is declared sound-only, so check colour and exposure before making the new take current (L0062).
- Never put a phrase that could be read as speech next to a quoted line, even as a comparison; describe the delivery in the face and the voice, and state that the quoted words are the only words spoken (L0063).
- A no-progress alert on a full-size take with a voice reference is not a hang while the GPU is at full load. Check the GPU before cancelling, and allow about 30 minutes for a 6 s shot and 40 for a 10 s shot (L0065).
- A drinking straw that is wrapped or short in the start picture grows to about twice the glass height once it is bare or stands in a glass, whatever the prompt says. Do not let a straw go into a glass inside the shot: end the shot before that, or start from a picture where the straw already stands in the glass at the right length (L0069).

`lesson list --model minimax-h3` shows lessons filed since the last review: read those as probed too.

## Failed

What this model does not do, so nobody spends a take learning it again.

- **Hand-to-hand contact does not render.** A slap on a reaching hand came back as a hand-hold, an escape with the wing, then a miss even from a start frame a split second before impact (3 takes, cap). Stage contact beats as one object moving (pull the basket away), a cut with the hit as sound, or another model.
