# WAN 2.2 (`wan-2.2`)

Workflow names this model has gone by: `wan2.2_14B`, `wan2.2_5B`, `THM_video_wan2_2_14B_fun_inpaint`, `THM_video_wan2_2_5B_ti2v_FLF2V`. The name on disk does not matter: `guide <workflow>` prints `model: wan-2.2` for any graph that drives it, and points here.

General prompt and reference craft is in `../doctrine/prompting.md`; this file is only what is true of this model.

## Shape

What the model takes, and the facts about its workflows that decide what a prompt can do.

Image-to-video, two variants in one family: the 14B pair (high-noise and low-noise models, first/last frame) and the 5B (fun-inpaint, start and end). The rules below were learned on 14B unless they say otherwise. `guide` says DEFAULT GUIDE on both today, so this file is the format authority.

- 3 s is the floor for start-only clips (2 s hard-crashes ComfyUI); 5 s is the recommended length; 8 s max.
- `quarter: true` is for drafts; a quarter take cannot be upscaled, so the final is a full-size regen (a new render, QC again).

## Proven

Held on real takes. A rule from a promotion review carries its lesson id.

- Posture is baked into the start frame; a seated start never stands up and a standing start is how costume fidelity survives a desk-to-dance beat.
- Seed rerolls change choreography a lot; a direction failure is often a seed failure, so reroll once before rewriting.
- Stills QC for real speed: grounded feet plus motion blur; running reads as gliding unless per-limb ground contact is written: `thick hind legs pump up and down in a full running stride, each foot strikes the pavement in turn with heavy footfalls, weight landing solidly on the ground every step, no sliding no floating no flying`.
- Anti-slow-mo prefix on impact clips, verbatim: `Real-time maximum sprint speed entire clip -- camera and subjects stay at full racing velocity through the impact frame, never slow motion, never bullet time, never speed ramp or deceleration into impact, collision at full sprint not slow-mo.` with negatives `slow motion, slow-mo, bullet time, speed ramp, deceleration on impact, freeze frame`.
- Impact lands in the final 20-30 percent; the first 70-80 percent shows the obstacle intact at full speed; `the obstacle is destroyed and stays destroyed - it never reassembles`.
- Framed artwork on a push-in: `the {medium} {subject} is clearly visible inside its {frame} from the very first frame to the last, never obscured by glare, reflection or blur, the artwork never changes`.
- Mirror-heavy rooms: exit toward the camera only, `camera LOCKED (no pan), mirror kept in the background behind them`.

## Probed

Vendor guidance, or held once: give each one probe take before a batch relies on it.

Nothing waiting here. `lesson list --model wan-2.2` shows lessons filed since the last review: read those as probed.

## Failed

What this model does not do, so nobody spends a take learning it again.

- Formation rotation cannot be end-frame conditioned; keep the anchors stable and describe a camera orbit instead.
