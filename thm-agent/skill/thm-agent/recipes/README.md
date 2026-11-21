# Recipes: one file per model

A recipe is what has been learned about **one model**, whatever its workflow file is called
this month. `guide <workflow>` reads the model out of the graph and prints the file to open.
A workflow whose graph is not recognised prints no model: work from its prompt guide, and if
you know what it drives, `workflows model NAME --model ID` records it against the graph, so
the answer survives the next rename.

Every file has the same four sections:

- **Shape**: what the model takes, and the facts about its workflows that decide what a
  prompt can do (negative or not, lengths, the format it reads).
- **Proven**: rules that held on real takes. One added by a promotion review carries its
  lesson id, `(L0042)`.
- **Probed**: vendor guidance, or something that held once. One probe take before a batch
  relies on it.
- **Failed**: what the model does not do.

Lessons filed since the last review are not in these files yet: `lesson list --model <id>`
prints them, and they read as Probed.

| model | file | kind | names it has gone by |
|---|---|---|---|
| MiniMax H3 | `minimax-h3.md` | video | `minimax_h3`, `minimax_h3_r2v`, `minimax_h3_r2v_enhancer`, `minimax_h3_r2v_export`, `minimax_h3_refmod_build`, `THM-video_minimax_h3_r2v` |
| Seedance 2.5 | `seedance-2.5.md` | video | `api_seedance2_5_r2v`, `api_seedance2_5_r2v_enhanced` |
| Seedance 1.5 pro | `seedance-1.5.md` | video | `api_bytedace_seedance1_5_i2v`, `api_bytedace_seedance1_5_flf2v`, `THM-api_bytedace_seedance1_5_i2v`, `THM-api_bytedace_seedance1_5_flf2v` |
| Kling start-end | `kling.md` | video | `api_kling_flf`, `THM-api_kling_flf`, `THM_api_kling_flf` |
| LTX 2.5 | `ltx-2.5.md` | video | `ltx2.5`, `THM-video_ltx2_5_flf2v` |
| WAN 2.2 | `wan-2.2.md` | video | `wan2.2_14B`, `wan2.2_5B`, `THM_video_wan2_2_14B_fun_inpaint`, `THM_video_wan2_2_5B_ti2v_FLF2V` |
| FLUX.2 Klein | `klein.md` | image | `klein`, `klein_enhanced`, `klein_multi_image` |
| Krea 2 turbo | `krea-2.md` | image | `krea2_turbo`, `THM-image_krea2_turbo_t2i_int8` |
| Moss | `moss.md` | image | `moss` |
| SDXL | `sdxl.md` | image | `sdxl_analog_madness`, `pose_factory` |
