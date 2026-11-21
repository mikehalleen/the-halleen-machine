# FLUX.2 Klein (`klein`)

Workflow names this model has gone by: `klein`, `klein_enhanced`, `klein_multi_image`. The name on disk does not matter: `guide <workflow>` prints `model: klein` for any graph that drives it, and points here.

General prompt and reference craft is in `../doctrine/prompting.md`; this file is only what is true of this model.

## Shape

What the model takes, and the facts about its workflows that decide what a prompt can do.

An image-edit model: the first bound reference is the canvas and the others are sources. The workflow carries its own format guide (`guide` says OWN GUIDE); write the bin prompt in that form.

- Klein has no negative encoder unless `workflows` reports `negative=True` (`has_negative`); on a workflow without one, everything in `negative` is silently inert, so express every constraint positively in the prompt. When a control seems not to work, check that it is wired before theorising about weighting.
- Address every bound reference by handle in the prompt; an unmentioned handle draws an `unused_handle` warning at render and contributes nothing reliable.
- Unfilled reference slots are safe; bind only what the beat needs.

## Proven

Held on real takes. A rule from a promotion review carries its lesson id.

- Casting recipe (van-halen): `posed as seen in @mike-og.png, but with his facial identity replaced by the likeness from @untitled.png; watermarks removed, skin tone and coloring retained from @mike-og.png, nose preserved from @mike-og.png like a very well done lifelike prosthetic, seamless facial integration matching body and facial skin tone and scale ... Match the film grain between the face and other parts of the skin. Do not make the face too big.`
- Multi-view sets: derive every other angle from the front plate in a Klein bin (`the exact same garment shown in @front.png, identical cut, fabric, colour and print scale, on the exact same headless mannequin`) rather than re-rolling text-to-image.
- **A radical reframe needs a nearer plate, not a better prompt.** Asking for a car's interior off an
  exterior three-quarter plate returned another exterior twice over; Klein holds the plate's composition.
  Rendering a wider or higher view first (here a straight overhead that already showed the cabin), binding
  that take as a second plate and citing it for what it shows (`the cabin is the one in @car.png, seen from
  directly above in that image: the same tan leather seats ... the same wood-rimmed wheel`) landed the
  interior first try. Same shape as the multi-view rule: derive each new view from the nearest view you
  already have.
- Multi-view sets of an object hold identity well when the object spec is repeated word for word in every
  prompt and only the viewpoint clause changes; ten angles of one car came back with the same paint, chrome,
  wheels, interior, ground and light.
- **Every person you mention appears.** "His shoulder at the right edge of frame" and "turned toward his
  friend, who sits off screen" each spawned a whole extra person (online-gaming). A single is written with
  nobody else named and the empty side described as set (`the left of frame is just the blurred brick wall
  and empty bar`); a shot that needs the other character is a full two-shot.
- **Lock left/right by wardrobe, not only by name**: `On the LEFT: Tommy @tommy.png, the man in the BLUE
  HOODIE ... On the RIGHT: Dev @dev.png, the man in the RED JERSEY`. Names and handles alone let Klein swap
  sides.
- **Say what is there, not what is bare.** `bare wrists with no watch` stripped Dev's white long sleeves;
  `his white long sleeves come down to his wrists, no watch, no jewelry` kept both.
- **A set with a counter (bar, desk, shop):** the counter is the line. Write it on every keyframe: `the
  camera stands on the bartender's side; the counter runs across the bottom of the frame between the camera
  and the customers; both men sit on the FAR side; nobody is on the camera's side`. Off-axis angles move
  the camera along the counter; a steep diagonal lets the subject slide onto the camera side, so keep the
  near edge of the counter crossing the frame in front of them.
- **Screen text is its own asset.** Render the app screen as a flat 720x1280 still with two to six large
  strings spelled out and no small print (`BROKER`, `LIVE`, `21 - 17`, `PLACE BET` came back exact first
  time); bind it and write `the screen clearly displays the app interface exactly as shown in @app.png`.
  Text written into a scene prompt garbles; fine print on a title card failed three times and was set in
  Pillow on a copy instead (`upload --from`).
- One phone needs `exactly one phone ... There is only one phone anywhere in the shot`; otherwise a second
  appears on the bar.
- Klein phone/object-toward-camera stills default to selfie POV: write `HER OWN ARM -- shoulder, elbow, forearm, hand` plus `knuckles and fingernails toward camera, fingertips curled over the edges, thumb hidden behind the phone, no palm anywhere`; grip is a coin flip per take, QC the hand every time.
- **The first reference is the canvas.** Bind the picture to keep first and what is added second, and name both handles. An object bound first took over the frame; a pose frame bound anywhere but first was ignored for eight tries. To copy a pose, move the pose frame to the first slot (`reorder_references`) and describe the face, the outfit and the room as swaps (L0017).

## Probed

Vendor guidance, or held once: give each one probe take before a batch relies on it.
- Seating: bind a passed still that has the seats right as the picture, keep it exactly, change only pose and expression, and tie each action to a side of frame. Words alone put the wrong person at the wheel in three of five two-shots (L0015).
- Klein holds the first reference's framing. A moderate move closer works; for a new angle or a large change of scale, drop the reference and render from words (L0016).
- Bind a real reference of an object rather than describing it: a described object came out as its literal name (a royal crown, a radio mast), the same object bound second landed (L0018).
- Text cards: place each line by position and say it appears exactly once; never describe empty space (it becomes a flat box or a repeated line); generate the whole card from text with every line described rather than editing a line in (L0019).
- To vary one attribute across a pair (one woman, two outfits), keep the plate, the character reference, the seed and the wording identical and change only that clause, or the pair reads as two people (L0020).
- A crowd inherited from a plate keeps its arms through every edit: bake the crowd's state into the plate by rendering the plate from text (L0021).
- Two characters: bind the passed single-character keyframe as the picture and add the second character into it. Binding both plates put one character's signature part on the neighbour three takes running (L0022).
- State which side of an object a person is on relative to the camera (`on the camera side, between the camera and the car`), or they are drawn behind it (L0023).
- When two similar-sized subjects keep fusing or trading parts, give each its own place with space between them rather than rewording their traits (L0060).
- To change one detail, write a one-line edit: name the one change and say nothing else changes (`Edit {0}. Make only this change: the dragon folds both wings shut. Nothing else changes.`). Re-describing the frame lets the model redraw what should stay (L0070).
- When an edit touches a named character in a group shot, bind that character's sheet as a reference and say the character stays exactly as in it; an edit asking only for a pose change recoloured the character (L0071).
- When a character from a sheet replaces one of several similar subjects, say it is the same size as the others in the frame, or it comes in at the sheet's scale (L0072).

`lesson list --model klein` shows lessons filed since the last review: read those as probed too.

## Failed

What this model does not do, so nobody spends a take learning it again.

- Klein does symmetric edits, object removal and face close-ups well; it cannot recolor one leg of a garment (both legs change every time) and resists re-framing a full body into a waist-up crop; crop or pixel-edit those instead.
