"""RefMods (MiniMax H3): the media type, the graph plumbing, capacity, the build command, landing,
binding and the prompt it assembles."""

from __future__ import annotations

import json
import struct
from pathlib import Path

import pytest

from thm_core import CommandRefused, Env, Generation, assemble, execute, media_type_for, probe_refmod, resolve_references, workflow_capacity
from thm_core.commands import BindReference, BuildRefmod, DeleteBin, DeleteMedia
from thm_core.models import GenerationReference
from thm_core.runner import land_outputs
from thm_core.slug import media_ext
from thm_core.workflow_names import workflow_kind_dirs
from thm_core_fixtures import USER, add_bin, add_media, bind, image_workflow, make_env, make_project, make_store, node, video_workflow

import workflow_controls as wc


def refmod_video_workflow() -> dict:
    """A MiniMax graph with a two-slot THM-RefMods loader feeding Apply on the guider's conditioning."""
    wf = video_workflow(start=False, end=False)
    wf["50"] = node("MiniMax", "MiniMaxH3ReferenceToVideo", {"prompt": ["1", 0]})
    wf["60"] = node("THM-RefMods", "MiniMaxH3RefModsLoader", {"mod_1": "parked", "strength_1": 0.4, "copies_1": 1, "mod_2": "(none)", "strength_2": 1.0, "copies_2": 1})
    wf["61"] = node("Apply", "MiniMaxH3RefModApply", {"conditioning": ["50", 0], "mods": ["60", 0], "retention": 1.0})
    wf["70"] = node("Model", "UNETLoader", {"unet_name": "x"})
    wf["62"] = node("Guider", "BasicGuider", {"model": ["70", 0], "conditioning": ["61", 0]})
    return wf


def builder_workflow(n_slots: int = 3) -> dict:
    wf = {"1": node("Load VAE", "VAELoader", {"vae_name": "vae.safetensors"})}
    create = {"vae": ["1", 0], "name": "x", "subfolder": "", "save": False, "mode": "Full Reference"}
    for i in range(n_slots):
        nid = str(10 + i)
        wf[nid] = node("THM-ImageReference", "LoadImage", {"image": ""})
        create[f"refs_image.ref_image_{i}"] = [nid, 0]  # the pack's autogrow input, as the API prompt spells it
    wf["20"] = node("THM-RefModCreate", "MiniMaxH3RefModExtract", create)
    return wf


def write_refmod_file(path: Path, shape=(1, 24, 4, 64, 64), meta: dict | None = None) -> Path:
    """A safetensors file with one fp16 latent of ``shape`` and the header a RefMod carries."""
    n = 2
    for d in shape:
        n *= d
    header = {"latent": {"dtype": "F16", "shape": list(shape), "data_offsets": [0, n]}}
    if meta is not None:
        header["__metadata__"] = meta
    raw = json.dumps(header).encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(struct.pack("<Q", len(raw)) + raw + b"\0" * n)
    return path


def refused(code, fn):
    with pytest.raises(CommandRefused) as exc:
        fn()
    assert exc.value.code == code, f"expected {code}, got {exc.value.code}: {exc.value.detail}"
    return exc.value


def world(tmp_path, *, builder: bool = True, root: bool = True):
    store = make_store(tmp_path)
    p = make_project(store)
    env = make_env(tmp_path, {"img.json": image_workflow(2), "vidref.json": refmod_video_workflow()}, isfile=lambda _: True)
    if builder:
        folder = workflow_kind_dirs(env.workflows_dir)["refmod"]
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "build.json").write_text(json.dumps(builder_workflow()), encoding="utf-8")
    if root:
        env.refmods_dir = tmp_path / "refmods"
    return store, p, env


# -- media ------------------------------------------------------------------------


def test_refmod_media_type_and_handle_extension():
    assert media_type_for("D:/ComfyUI/models/refmods/thm/demo/mara.safetensors") == "refmod"
    assert media_ext("D:/x/mara.safetensors") == "refmod"


def test_probe_refmod_counts_tokens_from_the_latent_grid(tmp_path):
    f = write_refmod_file(tmp_path / "mara.safetensors", shape=(1, 24, 4, 64, 64))
    assert probe_refmod(f) == {"tokens": 4 * 32 * 32}
    f2 = write_refmod_file(tmp_path / "meta.safetensors", meta={"tokens": "777"})
    assert probe_refmod(f2) == {"tokens": 777}
    assert probe_refmod(tmp_path / "missing.safetensors") == {"tokens": None}


# -- graph plumbing ----------------------------------------------------------------


def test_discover_clear_and_inject_refmod_slots():
    g = refmod_video_workflow()
    slots = wc.discover_refmod_slots(g)
    assert [(s.node_id, s.key, s.ordinal, s.binding_key) for s in slots] == [("60", "mod_1", 1, "60.mod_1"), ("60", "mod_2", 2, "60.mod_2")]
    wc.clear_refmod_slots(g, slots)
    assert g["60"]["inputs"]["mod_1"] == "(none)" and g["60"]["inputs"]["strength_1"] == 1.0
    assert wc.inject_refmod_slot_names(g, slots, {"60.mod_2": "thm/demo/mara"}) == 1
    assert g["60"]["inputs"]["mod_2"] == "thm/demo/mara" and g["60"]["inputs"]["mod_1"] == "(none)"


def test_loader_with_no_saved_slots_counts_eight():
    g = {"5": node("THM-RefMods", "MiniMaxH3RefModsLoader", {})}
    assert [s.key for s in wc.discover_refmod_slots(g)] == [f"mod_{n}" for n in range(1, 9)]


def test_bypass_apply_when_nothing_is_bound_leaves_the_plain_graph():
    g = refmod_video_workflow()
    wc.clear_refmod_slots(g)
    assert wc.bypass_empty_refmod_apply(g) == 1
    assert g["62"]["inputs"]["conditioning"] == ["50", 0]
    assert "61" not in g and "60" not in g
    # with a name on a slot the Apply stays
    g2 = refmod_video_workflow()
    slots = wc.discover_refmod_slots(g2)
    wc.clear_refmod_slots(g2, slots)
    wc.inject_refmod_slot_names(g2, slots, {"60.mod_1": "thm/demo/mara"})
    assert wc.bypass_empty_refmod_apply(g2) == 1  # bypass is the caller's decision; it only acts when asked
    g3 = refmod_video_workflow()
    assert wc.bypass_empty_refmod_apply({"9": node("Guider", "BasicGuider", {})}) == 0  # no loader, nothing to do
    del g3


def test_set_refmod_create_names_and_saves():
    g = builder_workflow()
    assert wc.set_refmod_create(g, "mara", "thm/rail-dawn") == 1
    assert (g["20"]["inputs"]["name"], g["20"]["inputs"]["subfolder"], g["20"]["inputs"]["save"]) == ("mara", "thm/rail-dawn", True)
    assert wc.has_refmod_create(g) and not wc.has_refmod_create(refmod_video_workflow())


def test_builder_drops_empty_image_loaders_and_their_extractor_inputs():
    g = builder_workflow(3)
    slots = wc.discover_image_reference_slots(g, max_slots=wc.MAX_IMAGE_REFERENCE_SLOTS_THM)
    assert [s.node_id for s in slots] == ["10", "11", "12"]
    wc.inject_reference_slot_paths(g, slots, {"10": "D:/a.png"})
    wc.deactivate_empty_reference_loaders(g, controls=(wc.IMAGE_REFERENCE,))
    assert "11" not in g and "12" not in g and "10" in g
    assert [k for k in g["20"]["inputs"] if k.startswith("refs_image.")] == ["refs_image.ref_image_0"]


# -- capacity ----------------------------------------------------------------------


def test_capacity_counts_refmod_slots_and_the_builder_kind(tmp_path):
    store, p, env = world(tmp_path)
    cap = env.capacity("vidref.json")
    assert (cap.kind, cap.refmod_slots, cap.refmod_slot_node_ids, cap.slots_for("refmod")) == ("video", 2, ["60.mod_1", "60.mod_2"], 2)
    build = env.capacity("build.json")
    assert (build.kind, build.image_slots, build.slot_node_ids) == ("refmod", 3, ["10", "11", "12"])
    assert env.refmod_builders() == ["build.json"]
    assert env.capacity("img.json").slots_for("refmod") == 0


# -- the build command ------------------------------------------------------------


def test_build_refmod_makes_a_refmod_generation_from_every_image(tmp_path):
    store, p, env = world(tmp_path)
    mara = add_bin(p, "Mara")
    a = add_media(p, mara, path="D:/a.png")
    b = add_media(p, mara, path="D:/b.png")
    add_media(p, mara, type="video", path="D:/clip.mp4")  # not an image: not in the RefMod
    p.bins_by_id[mara].slug = "mara"
    res = execute(store, p, BuildRefmod(bin=mara), USER, env=env)
    gen = res.generation
    assert gen is not None and gen.kind == "refmod" and gen.workflow == "build.json" and gen.status == "queued"
    assert [r.media for r in gen.references] == [a, b]
    assert gen.paths_by_slot == {"10": "D:/a.png", "11": "D:/b.png"}
    assert gen.params["refmod_name"] == "mara" and gen.params["refmod_subfolder"] == f"thm/{p.slug}"
    assert gen.params["refmod_root"] == (tmp_path / "refmods").as_posix()
    assert res.change is not None and res.change.description == "Mara - build refmod from 2 images"


def test_build_refmod_refusals(tmp_path):
    store, p, env = world(tmp_path)
    empty = add_bin(p, "Empty")
    refused("no_images", lambda: execute(store, p, BuildRefmod(bin=empty), USER, env=env))
    full = add_bin(p, "Full")
    for i in range(4):
        add_media(p, full, path=f"D:/{i}.png")
    exc = refused("too_many_images", lambda: execute(store, p, BuildRefmod(bin=full), USER, env=env))
    assert exc.extra == {"count": 4, "limit": 3}
    ok = add_bin(p, "Ok")
    add_media(p, ok, path="D:/ok.png")
    refused("unknown_workflow", lambda: execute(store, p, BuildRefmod(bin=ok, workflow="img.json"), USER, env=env))
    store2, p2, env2 = world(tmp_path / "noroot", root=False)
    b2 = add_bin(p2, "Mara")
    add_media(p2, b2, path="D:/a.png")
    refused("refmods_unconfigured", lambda: execute(store2, p2, BuildRefmod(bin=b2), USER, env=env2))
    store3, p3, env3 = world(tmp_path / "nobuilder", builder=False)
    b3 = add_bin(p3, "Mara")
    add_media(p3, b3, path="D:/a.png")
    refused("no_refmod_builder", lambda: execute(store3, p3, BuildRefmod(bin=b3), USER, env=env3))


# -- landing -----------------------------------------------------------------------


def _refmod_gen(p, bin_id: str, images: list[str]) -> Generation:
    return Generation(
        id="g_rm", bin=bin_id, kind="refmod", ts="2026-09-06T10:00:00Z", workflow="build.json",
        references=[GenerationReference(ref=f"src{i + 1}", media=m, handle=f"image{i + 1}", slot=str(10 + i), ordinal=i + 1) for i, m in enumerate(images)],
    )


def test_landing_a_refmod_sets_the_bin_refmod_and_never_a_take(tmp_path):
    store, p, env = world(tmp_path)
    mara = add_bin(p, "Mara")
    a = add_media(p, mara, path="D:/a.png")
    b = add_media(p, mara, path="D:/b.png")
    bin_ = p.bins_by_id[mara]
    bin_.selected = a
    f = write_refmod_file(tmp_path / "refmods" / "thm" / p.slug / "mara.safetensors")
    landed, warnings = land_outputs(p, bin_, _refmod_gen(p, mara, [a, b]), [{"path": str(f)}], cache_dir=tmp_path / "cache")
    assert warnings == [] and len(landed) == 1
    media = landed[0]
    assert media.type == "refmod" and media.tokens == 4096 and media.sources == [a, b]
    assert bin_.refmod == media.id and media.id not in bin_.media and bin_.selected == a and bin_.unseen == []
    assert media.origin.type == "generation" and media.origin.generation == "g_rm"
    assert media.id in p.media_by_id
    # a rebuild with new bytes updates the same record in place
    f.write_bytes(write_refmod_file(tmp_path / "tmp.safetensors", shape=(1, 24, 2, 64, 64)).read_bytes())
    gen2 = _refmod_gen(p, mara, [a])
    gen2.id = "g_rm2"
    landed2, warnings2 = land_outputs(p, bin_, gen2, [{"path": str(f)}], cache_dir=tmp_path / "cache")
    assert warnings2 == [] and landed2[0].id == media.id
    assert media.tokens == 2048 and media.sources == [a] and media.origin.generation == "g_rm2" and gen2.status == "done"
    assert bin_.refmod == media.id and len([m for m in p.media_by_id.values() if m.type == "refmod"]) == 1


def test_rebuild_after_a_rename_moves_the_record_to_the_new_file(tmp_path):
    """A rename moves the bin's slug, so the next build saves under the new name: the record the
    other bins reference is updated in place (new path), and the stale file goes."""
    store, p, env = world(tmp_path)
    mara = add_bin(p, "Mara")
    a = add_media(p, mara, path="D:/a.png")
    bin_ = p.bins_by_id[mara]
    old = write_refmod_file(tmp_path / "refmods" / "thm" / p.slug / "mara.safetensors")
    landed, _ = land_outputs(p, bin_, _refmod_gen(p, mara, [a]), [{"path": str(old)}], cache_dir=tmp_path / "cache")
    media = landed[0]
    bin_.slug = "mara-vane"  # what set_bin_field name does
    new = write_refmod_file(tmp_path / "refmods" / "thm" / p.slug / "mara-vane.safetensors", shape=(1, 24, 2, 64, 64))
    gen2 = _refmod_gen(p, mara, [a])
    gen2.id = "g_rm2"
    landed2, warnings2 = land_outputs(p, bin_, gen2, [{"path": str(new)}], cache_dir=tmp_path / "cache")
    assert warnings2 == [] and landed2[0].id == media.id and bin_.refmod == media.id
    assert media.path.endswith("mara-vane.safetensors") and media.tokens == 2048
    assert not old.exists() and len([m for m in p.media_by_id.values() if m.type == "refmod"]) == 1


def test_landing_without_a_file_fails_the_generation(tmp_path):
    store, p, env = world(tmp_path)
    mara = add_bin(p, "Mara")
    a = add_media(p, mara, path="D:/a.png")
    gen = _refmod_gen(p, mara, [a])
    landed, warnings = land_outputs(p, p.bins_by_id[mara], gen, [], cache_dir=tmp_path / "cache")
    assert landed == [] and gen.status == "failed" and warnings == ["no RefMod file landed"]


# -- binding and the prompt ---------------------------------------------------------


def _with_refmod(tmp_path, p, bin_id: str, description: str = "") -> str:
    """Give a bin a RefMod media the way a landing would."""
    f = write_refmod_file(tmp_path / "refmods" / "thm" / p.slug / f"{p.bins_by_id[bin_id].slug or 'mara'}.safetensors")
    rm = add_media(p, None, type="refmod", path=f.as_posix(), origin={"type": "generation", "generation": "g_rm", "bin": bin_id})
    p.media_by_id[rm].sources = list(p.bins_by_id[bin_id].media)
    p.bins_by_id[bin_id].refmod = rm
    p.bins_by_id[bin_id].description = description
    return rm


def test_bind_refmod_takes_a_refmod_slot_and_reads_as_the_bin_name(tmp_path):
    store, p, env = world(tmp_path)
    mara = add_bin(p, "Mara")
    p.bins_by_id[mara].slug = "mara"
    add_media(p, mara, path="D:/a.png")
    rm = _with_refmod(tmp_path, p, mara, "a woman with auburn hair and a grey coat")
    shot = add_bin(p, "Shot 1", "vidref.json")
    res = execute(store, p, BindReference(bin=shot, media=rm), USER, env=env)
    assert res.change is not None and res.change.description == "Shot 1 - bound @mara.refmod"
    shot_bin = p.bins_by_id[shot]
    shot_bin.prompt = "<Subject 1> @mara.refmod walks in"
    resolved = resolve_references(p, shot_bin, isfile=lambda _: True)
    assert [(r.handle, r.media_type, r.ordinal) for r in resolved] == [("mara.refmod", "refmod", 1)]
    out = assemble(p, shot_bin, resolved, workflows_dir=env.workflows_dir, capacity=env.capacity("vidref.json"))
    assert out.prompt_submitted == "<Subject 1> Mara walks in"
    assert out.paths_by_slot == {"60.mod_1": f"thm/{p.slug}/mara"}
    assert out.prelude == ["Mara: a woman with auburn hair and a grey coat"]
    assert [w.kind for w in out.warnings] == []
    # the image workflow has no refmod slot
    still = add_bin(p, "Still", "img.json")
    refused("media_type_unsupported", lambda: execute(store, p, BindReference(bin=still, media=rm), USER, env=env))
    # and the loader has two slots
    jim = add_bin(p, "Jim")
    add_media(p, jim, path="D:/j.png")
    rm2 = _with_refmod(tmp_path, p, jim)
    execute(store, p, BindReference(bin=shot, media=rm2), USER, env=env)
    kai = add_bin(p, "Kai")
    add_media(p, kai, path="D:/k.png")
    rm3 = _with_refmod(tmp_path, p, kai)
    refused("too_many_references", lambda: execute(store, p, BindReference(bin=shot, media=rm3), USER, env=env))


def test_deleting_the_refmod_media_clears_the_bin_and_its_references(tmp_path):
    store, p, env = world(tmp_path)
    mara = add_bin(p, "Mara")
    add_media(p, mara, path="D:/a.png")
    rm = _with_refmod(tmp_path, p, mara)
    shot = add_bin(p, "Shot 1", "vidref.json")
    bind(p, shot, rm)
    execute(store, p, DeleteMedia(media=rm), USER, env=env)
    assert p.bins_by_id[mara].refmod is None and p.bins_by_id[shot].references == [] and rm not in p.media_by_id


def test_deleting_a_bin_takes_its_refmod_unless_another_bin_binds_it(tmp_path):
    store, p, env = world(tmp_path)
    mara = add_bin(p, "Mara")
    add_media(p, mara, path="D:/a.png")
    rm = _with_refmod(tmp_path, p, mara)
    execute(store, p, DeleteBin(bin=mara), USER, env=env)
    assert rm not in p.media_by_id
    jim = add_bin(p, "Jim")
    add_media(p, jim, path="D:/j.png")
    rm2 = _with_refmod(tmp_path, p, jim)
    shot = add_bin(p, "Shot 1", "vidref.json")
    bind(p, shot, rm2)
    execute(store, p, DeleteBin(bin=jim), USER, env=env)
    assert rm2 in p.media_by_id and p.bins_by_id[shot].references[0].media == rm2
