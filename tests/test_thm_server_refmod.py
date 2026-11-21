"""thm_server: the RefMod fields a bin detail and the workflow list carry, and the build command's refusals."""

import json

import pytest

from thm_core.workflow_names import workflow_kind_dirs
from thm_server_fixtures import seeded_world


@pytest.fixture
def world(tmp_path):
    return seeded_world(tmp_path)


def test_bin_detail_carries_refmod_fields(world):
    r = world.client.get(f"/api/projects/{world.slug}/bins/{world.mara}")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["refmod"] is None and body["refmod_stale"] is False
    assert body["refmod_possible"] is False  # the seeded server has no refmods root and no builder
    assert body["capacity"]["refmod_slots"] == 0 and body["capacity"]["refmod_slot_node_ids"] == []
    assert body["bin"]["refmod"] is None


def test_build_refmod_is_refused_without_a_refmods_root(world):
    r = world.client.post(f"/api/projects/{world.slug}/commands/build_refmod", json={"bin": world.mara})
    assert r.status_code == 409, r.text
    assert r.json()["code"] == "refmods_unconfigured"


def test_workflow_list_shows_a_builder_as_kind_refmod(world):
    folder = workflow_kind_dirs(world.env.workflows_dir)["refmod"]
    folder.mkdir(parents=True, exist_ok=True)
    graph = {
        "1": {"class_type": "VAELoader", "inputs": {"vae_name": "v"}, "_meta": {"title": "Load VAE"}},
        "10": {"class_type": "LoadImage", "inputs": {"image": ""}, "_meta": {"title": "THM-ImageReference"}},
        "20": {"class_type": "MiniMaxH3RefModExtract", "inputs": {"vae": ["1", 0], "refs_image.ref_image_0": ["10", 0], "name": "x", "save": False}, "_meta": {"title": "THM-RefModCreate"}},
    }
    (folder / "build.json").write_text(json.dumps(graph), encoding="utf-8")
    r = world.client.get("/api/workflows")
    assert r.status_code == 200, r.text
    by_name = {w["name"]: w for w in r.json()}
    assert by_name["build.json"]["kind"] == "refmod" and by_name["build.json"]["image_slots"] == 1
    assert by_name["img.json"]["refmod_slots"] == 0
