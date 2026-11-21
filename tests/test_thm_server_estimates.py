"""Render-time estimates (``thm_server.estimates``): defaults built from the history on disk and
established by a fresh install's first renders, a project refining its own, references moving
the profile, video time kept per second of output, and the queue wait never counted."""

import json

import pytest

from thm_core.models import Generation, GenerationReference
from thm_core_fixtures import add_bin, add_media, make_project, make_store
from thm_server.estimates import SEED_N, Estimator

_n = {"g": 0}


def gen(p, bin_id, *, workflow="vid.json", kind="video", secs=None, length=5.0, quarter=False, refs=(), status="done", ts=None):
    _n["g"] += 1
    params = {"length_s": length} if kind == "video" else {}
    if quarter:
        params["quarter"] = True
    return Generation(
        id=f"g_{_n['g']:04d}", bin=bin_id, kind=kind, ts=ts or f"2026-11-01T00:{_n['g'] % 60:02d}:00Z", workflow=workflow, params=params, status=status,
        exec_seconds=secs, references=[GenerationReference(ref=f"r{i}", media=m, handle=f"h{i}") for i, m in enumerate(refs)],
    )


@pytest.fixture
def world(tmp_path):
    store = make_store(tmp_path)
    p = make_project(store)
    return store, p, tmp_path


def test_a_fresh_install_has_no_estimate_until_a_render_of_the_profile_lands(world):
    store, p, tmp = world
    b = add_bin(p, "Shot", workflow="vid.json")
    est = Estimator(store, tmp / "workflows")
    assert est.estimate(p, gen(p, b)) is None
    landed = gen(p, b, secs=100.0, length=5.0)
    store.append_generation(p, landed)
    est.landed(p, landed)
    # 20 s per output second: a 10 s clip of the same profile is 200 s
    assert est.estimate(p, gen(p, b, length=10.0)) == pytest.approx(200.0)
    data = json.loads(est.path.read_text(encoding="utf-8"))
    assert data["profiles"]["wf:vid|video|full|s"]["seconds"] == pytest.approx(20.0)


def test_defaults_come_from_history_and_stop_after_the_first_few(world):
    store, p, tmp = world
    b = add_bin(p, "Still", workflow="img.json")
    for i in range(SEED_N + 3):
        store.append_generation(p, gen(p, b, workflow="img.json", kind="image", secs=10.0 + i))
    est = Estimator(store, tmp / "workflows")
    assert len(est.defaults()["wf:img|image|full|x"]) == SEED_N  # the latest few
    other = make_project(store, "Second Promo")
    late = gen(other, b, workflow="img.json", kind="image", secs=500.0)
    est.landed(other, late)
    assert 500.0 not in est.defaults()["wf:img|image|full|x"]  # established: a project's renders never move it


def test_a_project_refines_its_own_estimate_and_no_other(world):
    store, p, tmp = world
    b = add_bin(p, "Still", workflow="img.json")
    est = Estimator(store, tmp / "workflows")
    first = gen(p, b, workflow="img.json", kind="image", secs=20.0)
    est.landed(p, first)  # the default: 20 s
    other = make_project(store, "Slow Machine Promo")
    ob = add_bin(other, "Still", workflow="img.json")
    for _ in range(2):
        store.append_generation(other, gen(other, ob, workflow="img.json", kind="image", secs=60.0))
    # two of its own at 60 against a default of 20 (worth two renders): halfway
    assert est.estimate(other, gen(other, ob, workflow="img.json", kind="image")) == pytest.approx(40.0)
    for _ in range(3):
        store.append_generation(other, gen(other, ob, workflow="img.json", kind="image", secs=60.0))
    assert est.estimate(other, gen(other, ob, workflow="img.json", kind="image")) == pytest.approx(60.0)
    # the first project still reads the default
    assert est.estimate(p, gen(p, b, workflow="img.json", kind="image")) == pytest.approx(20.0)


def test_video_references_are_their_own_profile_with_a_broader_fallback(world):
    store, p, tmp = world
    b = add_bin(p, "Shot", workflow="vid.json")
    img = add_media(p, b, type="image")
    clip = add_media(p, b, type="video")
    est = Estimator(store, tmp / "workflows")
    est.landed(p, gen(p, b, secs=50.0, length=5.0, quarter=True, refs=[img]))
    est.landed(p, gen(p, b, secs=150.0, length=5.0, quarter=True, refs=[img, clip]))
    assert est.estimate(p, gen(p, b, length=5.0, quarter=True, refs=[img])) == pytest.approx(50.0)
    assert est.estimate(p, gen(p, b, length=5.0, quarter=True, refs=[img, clip])) == pytest.approx(150.0)
    # three images and no clip: not seen exactly, so the same workflow with no video reference
    many = [add_media(p, b, type="image") for _ in range(3)]
    assert est.estimate(p, gen(p, b, length=5.0, quarter=True, refs=many)) == pytest.approx(50.0)
    # full size was never rendered: no estimate rather than a quarter-size guess
    assert est.estimate(p, gen(p, b, length=5.0, refs=[img])) is None


def test_only_landed_renders_with_a_time_count(world):
    store, p, tmp = world
    b = add_bin(p, "Shot", workflow="vid.json")
    est = Estimator(store, tmp / "workflows")
    est.landed(p, gen(p, b, secs=None))
    est.landed(p, gen(p, b, secs=80.0, status="failed"))
    assert est.estimate(p, gen(p, b)) is None


# -- the agent's plan: renders it means to send and has not queued ------------------------


def test_a_plan_is_estimated_from_the_bin_and_goes_as_each_render_is_queued(world):
    from thm_core import CommandContext, CommandRefused, execute
    from thm_core.commands import PostMessage, SetRenderPlan, consume_plan
    from thm_core.models import PlannedRender
    from thm_core_fixtures import USER, live_session, make_env

    store, p, tmp = world
    env = make_env(tmp)
    live_session(p)
    a = add_bin(p, "Shot A", workflow="vid.json", length_s=6.0)
    b = add_bin(p, "Shot B", workflow="vid.json", length_s=3.0)
    est = Estimator(store, tmp / "workflows")
    est.landed(p, gen(p, a, secs=60.0, length=6.0, quarter=True))  # 10 s per output second
    agent = CommandContext(actor="agent", inbox_cursor=store.message_cursor(p))
    execute(store, p, SetRenderPlan(items=[PlannedRender(bin=a, params={"quarter": True}), PlannedRender(bin=b, params={"quarter": True}), PlannedRender(bin=a)]), agent, env=env)
    plan = p.agent_session.plan
    # code does the estimating: 60 s and 30 s; the full-size one has no history yet
    assert [est.planned(p, item, env) for item in plan] == [pytest.approx(60.0), pytest.approx(30.0), None]
    # a queued render for a bin takes its first planned entry
    assert consume_plan(p, [gen(p, a, status="queued")])
    assert [(i.bin, i.params) for i in p.agent_session.plan] == [(b, {"quarter": True}), (a, {})]
    assert not consume_plan(p, [gen(p, b, status="held")])  # saved for later is not sent
    # the user cannot set it; a report (goal reached) clears it
    with pytest.raises(CommandRefused):
        execute(store, p, SetRenderPlan(items=[]), USER, env=env)
    execute(store, p, PostMessage(text="done", kind="report", why="goal met"), CommandContext(actor="agent", inbox_cursor=store.message_cursor(p)), env=env)
    assert p.agent_session.plan == []
