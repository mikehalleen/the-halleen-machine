"""The lesson log (thm_core.lessons, /api/lessons, `cli.py lesson`) and the model a workflow
drives (thm_core.workflow_models, WorkflowInfo.model, `cli.py guide`). No network, no ComfyUI."""

import json
import sys
from pathlib import Path

import pytest

from thm_core import workflow_models as wm
from thm_core.commands import SetProjectSettings
from thm_core.lessons import REVIEW_THRESHOLD, LessonLog, LessonRefused, lessons_path
from thm_core import execute
from thm_core_fixtures import USER
from thm_server_fixtures import seeded_world

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "thm-agent"))
import cli  # noqa: E402

BASE = "http://thm.test"
AGENT = {"x-thm-actor": "agent"}


def _transport(client):
    def send(method, url, body, headers):
        r = client.request(method, url[len(BASE):], content=body, headers=headers)
        return r.status_code, r.content, dict(r.headers)

    return send


def _lesson(**over):
    body = {"axis": "continuity", "observation": "the car flipped sides between shots 4 and 5", "rule": "state the car's screen side in every shot of a driving scene", "model": "minimax-h3"}
    body.update(over)
    return body


# -- the log ----------------------------------------------------------------------


def test_log_numbers_lessons_and_survives_a_torn_line(tmp_path):
    log = LessonLog(tmp_path / "lessons.jsonl")
    a = log.add(axis="count", observation="six dancers became seven", rule="lock the count in the prompt", project="p1", evidence=["m_aaaa1111"])
    with open(log.path, "a", encoding="utf-8") as f:
        f.write('{"id": "L00\n')  # a write cut off mid-line
    b = log.add(axis="size", observation="the close-up came back as a medium", rule="name the size first", model="ltx-2.5")
    assert (a.id, b.id) == ("L0001", "L0002")
    assert [x.id for x in log.list(model="ltx-2.5")] == ["L0002"]
    assert log.get("L0001").sightings[0].evidence == ["m_aaaa1111"]


def test_second_project_proves_a_candidate(tmp_path):
    log = LessonLog(tmp_path / "lessons.jsonl")
    a = log.add(axis="count", observation="x", rule="lock the count", project="p1")
    assert log.sight(a.id, project="p1").status == "candidate"  # the same project twice proves nothing
    assert log.sight(a.id, project="p2").status == "proven"
    assert log.get(a.id).projects == ["p1", "p2"]


def test_log_refuses_what_does_not_fit(tmp_path):
    log = LessonLog(tmp_path / "lessons.jsonl")
    for kwargs, code in (
        ({"axis": "vibes"}, "bad_axis"),
        ({"rung": "medium"}, "bad_rung"),
        ({"target": "somewhere"}, "bad_target"),
        ({"model": "Not A Model"}, "bad_model"),
        ({"rule": "  "}, "rule_required"),
        ({"observation": ""}, "observation_required"),
    ):
        with pytest.raises(LessonRefused) as exc:
            log.add(**{"axis": "count", "observation": "x", "rule": "y", **kwargs})
        assert exc.value.code == code
    log.add(axis="count", observation="x", rule="Lock the count")
    with pytest.raises(LessonRefused) as exc:
        log.add(axis="count", observation="again", rule="lock the count")
    assert exc.value.code == "duplicate_lesson"
    for target in ("recipes/minimax-h3.md", "doctrine/filmmaking.md#continuity", "SKILL.md", "../thm-performance/SKILL.md", "system-prompt:minimax_h3"):
        log.add(axis="count", observation="x", rule=f"rule for {target}", target=target)


def test_promotion_needs_a_target_and_resets_the_nudge(tmp_path):
    log = LessonLog(tmp_path / "lessons.jsonl")
    made = [log.add(axis="count", observation="x", rule=f"rule {i}", project="p1") for i in range(REVIEW_THRESHOLD)]
    for x in made:
        log.sight(x.id, project="p2")
    assert log.summary()["review_due"] is True
    log.mark_nudged()
    assert log.summary()["review_due"] is False  # told once
    with pytest.raises(LessonRefused) as exc:
        log.set(made[0].id, status="promoted")
    assert exc.value.code == "target_required"
    log.set(made[0].id, status="promoted", target="recipes/klein.md", note="written into Proven")
    s = log.summary()
    assert (s["promoted"], s["proven"], s["review_due"]) == (1, REVIEW_THRESHOLD - 1, False)
    extra = log.add(axis="count", observation="x", rule="one more", project="p1")
    log.sight(extra.id, project="p2")
    assert log.summary()["review_due"] is True  # a review happened; the count is back over the line
    with pytest.raises(LessonRefused):
        log.sight(log.set(made[1].id, status="retired", note="model gone").id, project="p3")


# -- the routes -------------------------------------------------------------------


def test_agent_files_and_sights_but_cannot_review(tmp_path):
    w = seeded_world(tmp_path)
    r = w.client.post("/api/lessons", json=_lesson(project=w.slug, evidence=[w.take]), headers=AGENT)
    assert r.status_code == 200, r.text
    lesson = r.json()
    assert lesson["id"] == "L0001" and lesson["status"] == "candidate" and lesson["by"] == "agent"
    assert lessons_path(w.settings.projects_dir).is_file()
    assert w.slug in w.store.list_projects() and "_agent" not in w.store.list_projects()

    assert w.client.post("/api/lessons", json=_lesson(), headers=AGENT).json()["code"] == "duplicate_lesson"
    assert w.client.post("/api/lessons", json=_lesson(axis="vibes"), headers=AGENT).status_code == 422
    assert w.client.post("/api/lessons/L0001/sighting", json={"project": "another"}, headers=AGENT).json()["status"] == "proven"
    assert w.client.post("/api/lessons/L0001", json={"target": "doctrine/filmmaking.md#continuity"}, headers=AGENT).status_code == 200

    refused = w.client.post("/api/lessons/L0001", json={"status": "promoted"}, headers=AGENT)
    assert (refused.status_code, refused.json()["code"]) == (403, "wrong_actor")
    done = w.client.post("/api/lessons/L0001", json={"status": "promoted", "note": "in the doctrine"})
    assert done.status_code == 200 and done.json()["status"] == "promoted"
    assert w.client.post("/api/lessons/L0001", json={"rule": "something else"}, headers=AGENT).json()["code"] == "lesson_closed"
    assert w.client.get("/api/lessons/L9999").status_code == 404
    assert [x["id"] for x in w.client.get("/api/lessons", params={"model": "minimax-h3", "status": "promoted"}).json()] == ["L0001"]
    assert w.client.get("/api/lessons/summary").json()["promoted"] == 1


def test_a_private_project_is_never_named_in_the_log(tmp_path):
    w = seeded_world(tmp_path)
    execute(w.store, w.registry.get(w.slug), SetProjectSettings(private=True), USER, env=w.env)
    for headers in (AGENT, {}):
        r = w.client.post("/api/lessons", json=_lesson(project=w.slug), headers=headers)
        assert (r.status_code, r.json()["code"]) == (403, "private_project")
    assert w.client.get("/api/lessons", params={"project": w.slug}).status_code == 403
    assert not lessons_path(w.settings.projects_dir).exists()
    assert w.client.post("/api/lessons", json=_lesson(), headers=AGENT).status_code == 200  # without the project it is fine


def test_review_due_is_told_to_the_agent_once(tmp_path):
    w = seeded_world(tmp_path)
    ids = [w.client.post("/api/lessons", json=_lesson(rule=f"rule {i}", project="one"), headers=AGENT).json()["id"] for i in range(REVIEW_THRESHOLD)]
    answers = [w.client.post(f"/api/lessons/{i}/sighting", json={"project": "two"}, headers=AGENT).json()["review_due"] for i in ids]
    assert answers == [False] * (REVIEW_THRESHOLD - 1) + [True]
    assert w.client.post(f"/api/lessons/{ids[0]}/sighting", json={"project": "three"}, headers=AGENT).json()["review_due"] is False


# -- the model a workflow drives ---------------------------------------------------


def test_model_is_read_from_the_graph_not_the_name():
    graph = {"1": {"class_type": "UNETLoader", "inputs": {"unet_name": "ltx-2.5-22b-distilled-transformer-comfy-int8-convrot.safetensors"}}}
    assert wm.detect_model(graph, "anything_at_all.json") == "ltx-2.5"
    assert wm.detect_model({"1": {"class_type": "KlingStartEndFrameNode", "inputs": {}}}, "x.json") == "kling"
    assert wm.detect_model({"1": {"class_type": "ByteDanceImageToVideoNode", "inputs": {"model": "seedance-1-5-pro-251215"}}}, "x.json") == "seedance-1.5"
    assert wm.detect_model({"1": {"class_type": "SomethingNew", "inputs": {}}}, "minimax_h3_r2v_export.json") == "minimax-h3"  # an old name still lands
    assert wm.detect_model({"1": {"class_type": "SomethingNew", "inputs": {}}}, "mystery.json") is None
    assert len({m.id for m in wm.MODELS}) == len(wm.MODELS)


def test_override_follows_the_graph_through_a_rename(tmp_path):
    wdir = tmp_path / "workflows"
    wdir.mkdir()
    graph = {"1": {"class_type": "UNETLoader", "inputs": {"unet_name": "brand_new_model_v1.safetensors"}}}
    assert wm.model_for_graph(graph, "newthing.json", wdir) is None
    wm.set_override(wdir, graph, "newthing.json", "brand-new")
    assert wm.model_for_graph(graph, "renamed_later.json", wdir) == "brand-new"
    retitled = {"7": {"class_type": "UNETLoader", "inputs": {"unet_name": "brand_new_model_v1.safetensors"}, "_meta": {"title": "x"}}}
    assert wm.model_for_graph(retitled, "third_name.json", wdir) == "brand-new"
    wm.set_override(wdir, graph, "newthing.json", None)
    assert wm.model_for_graph(graph, "renamed_later.json", wdir) is None


def test_every_curated_workflow_has_a_model():
    root = Path(__file__).resolve().parents[1]
    missing = []
    for folder in ("workflows_image", "workflows_video", "workflows_refmod"):
        for path in sorted((root / folder).glob("*.json")):
            if path.name.startswith("_"):
                continue
            if wm.model_for_path(path) is None:
                missing.append(f"{folder}/{path.name}")
    assert not missing, f"add a ModelDef (thm_core/workflow_models.py) and a recipe for: {missing}"


def test_workflow_info_carries_the_model_and_the_route_sets_it(tmp_path):
    w = seeded_world(tmp_path)
    path = w.wdir.parent / "workflows_image" / "img.json"
    graph = json.loads(path.read_text(encoding="utf-8"))
    graph["900"] = {"class_type": "UNETLoader", "inputs": {"unet_name": "some_unreleased_model.safetensors"}}
    path.write_text(json.dumps(graph), encoding="utf-8")
    info = w.client.get("/api/workflows/img.json").json()
    assert info["model"] is None  # no known model in this graph
    assert w.client.post("/api/workflows/img.json/model", json={"model": "Bad Id"}).json()["code"] == "bad_model"
    assert w.client.post("/api/workflows/nope.json/model", json={"model": "klein"}).status_code == 404
    tagged = w.client.post("/api/workflows/img.json/model", json={"model": "klein"}, headers=AGENT).json()
    assert (tagged["model"], tagged["model_label"]) == ("klein", "FLUX.2 Klein")
    assert {x["name"]: x["model"] for x in w.client.get("/api/workflows").json()}["img.json"] == "klein"
    # the file is renamed: the answer follows the graph
    (w.wdir.parent / "workflows_image" / "img.json").rename(w.wdir.parent / "workflows_image" / "stills.json")
    assert w.client.get("/api/workflows/stills.json").json()["model"] == "klein"


# -- the CLI ----------------------------------------------------------------------


def test_cli_lesson_and_guide(tmp_path, monkeypatch, capsys):
    w = seeded_world(tmp_path)
    monkeypatch.setattr(cli, "STATE_DIR", tmp_path / "state")
    monkeypatch.setattr(cli, "RECIPES_DIR", tmp_path / "recipes")
    (tmp_path / "recipes").mkdir()
    (tmp_path / "recipes" / "klein.md").write_text("# Klein\n", encoding="utf-8")
    run = lambda *argv: cli.main(["--server", BASE, *argv], transport=_transport(w.client))  # noqa: E731

    assert run("workflows", "model", "img.json", "--model", "klein") == 0
    assert run("guide", "img.json") == 0
    out = capsys.readouterr().out
    assert "model: klein" in out and "klein.md" in out and "format: DEFAULT GUIDE" in out

    assert run("--project", w.slug, "lesson", "add", "--axis", "identity", "--saw", "the face drifted by take 3", "--rule", "bind the face reference first", "--workflow", "img.json", "--evidence", w.take) == 0
    out = capsys.readouterr().out
    assert "filed L0001 candidate" in out and "klein" in out
    assert run("lesson", "add", "--axis", "identity", "--saw", "x") == 2  # no rule
    assert run("lesson", "add", "--axis", "identity", "--saw", "x", "--rule", "y", "--evidence", "not-an-id") == 2
    capsys.readouterr()
    assert run("--project", "elsewhere", "lesson", "again", "L0001", "--note", "same drift") == 0
    assert "proven" in capsys.readouterr().out
    assert run("lesson", "list", "--model", "klein") == 0
    assert "L0001 proven" in capsys.readouterr().out
    assert run("guide", "img.json") == 0
    assert "lessons: 1 not yet in the recipe" in capsys.readouterr().out
    assert run("--json", "lesson", "axes") == 0
    assert "continuity" in json.loads(capsys.readouterr().out)["axes"]
    assert "lesson" in cli.DOING and "lesson" in cli.HANDLERS
