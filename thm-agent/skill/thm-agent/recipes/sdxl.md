# SDXL (`sdxl`)

Workflow names this model has gone by: `sdxl_analog_madness`, `pose_factory`. The name on disk does not matter: `guide <workflow>` prints `model: sdxl` for any graph that drives it, and points here.

General prompt and reference craft is in `../doctrine/prompting.md`; this file is only what is true of this model.

## Shape

What the model takes, and the facts about its workflows that decide what a prompt can do.

Checkpoint text-to-image with a negative encoder: `sdxl_analog_madness` (Analog Madness, with a LoRA loader) for character and location plates, and `pose_factory` (a control-net preprocessor in the graph) for pose plates. `guide` says DEFAULT GUIDE, so this file is the format authority.

Settings the plates were made at: cfg 4.0, dpmpp_2m_sde, karras. Setting LoRAs at 0.5-0.6 with their trigger word.

## Proven

Held on real takes. A rule from a promotion review carries its lesson id.

- Rotation words fail on SDXL; front-load the view, weight it `(rear view seen from behind:1.5)`, describe what the camera can and cannot see, and negate the front-view default per angle.
- Location plates: `empty environment, no people` in the positive and `people, character, face, hands, shoppers` in the negative (ugc-skincare).
- Character plates at true scale: `((human for scale)) adult man stands next to him` beside a creature or a vehicle, so every composite that binds the plate inherits the size (crash-test-dinos).

## Probed

Vendor guidance, or held once: give each one probe take before a batch relies on it.

Nothing waiting here. `lesson list --model sdxl` shows lessons filed since the last review: read those as probed.

## Failed

What this model does not do, so nobody spends a take learning it again.

Nothing recorded yet.
