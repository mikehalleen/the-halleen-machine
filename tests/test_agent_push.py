"""The agent no longer decides to keep listening or to remember the mode rules: the server states
the rules and the cards waiting on every answer, ``stream`` never stops, and the supervisor's relay
pushes events into the agent. Driven through Starlette's TestClient; no network, no ComfyUI."""

import json
import sys
import threading
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from thm_runner import relay
from thm_server_fixtures import seeded_world
from test_thm_client_tools import BASE, _app, _transport, _user_post, varying_launcher

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "thm-agent"))
import cli  # noqa: E402
from thm_client import ThmClient, ThmError  # noqa: E402


@pytest.fixture(autouse=True)
def _state_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "STATE_DIR", tmp_path / "state")


def _live(http, world, mode="image_review"):
    _user_post(http, world.slug, "start_session", {"notes": "go", "mode": mode})
    agent = ThmClient(BASE, transport=_transport(http))
    agent.connect(world.slug, "claude-code")
    agent.inbox(world.slug)
    return agent


def _take(gen, n):
    return [next(gen) for _ in range(n)]


# -- the server states the rules, every call ------------------------------------------


def test_every_answer_carries_the_rules_and_the_pending_cards(tmp_path, capsys):
    world = seeded_world(tmp_path)
    with TestClient(_app(world, tmp_path, varying_launcher())) as http:
        agent = _live(http, world, mode="manual")
        assert agent.rules and "approve" in agent.rules and "drafts off" in agent.rules
        assert agent.pending_cards == 0
        _user_post(http, world.slug, "set_session_mode", {"drafts": True})
        _, _ = agent.inbox(world.slug)
        assert "drafts ON" in agent.rules

        # the CLI prints it after the call, so it is read every time rather than remembered
        cli.save_state(world.slug, session=agent.session, cursor=agent.cursor, mode=agent.mode)
        rc = cli.main(["--server", BASE, "--project", world.slug, "inbox"], transport=_transport(http))
        out = capsys.readouterr().out
        assert rc == 0 and "[state manual, draft mode]" in out and "no card is waiting on the user" in out


def test_a_mode_changed_refusal_states_the_new_rules(tmp_path):
    world = seeded_world(tmp_path)
    with TestClient(_app(world, tmp_path, varying_launcher())) as http:
        agent = _live(http, world, mode="auto")
        _user_post(http, world.slug, "set_session_mode", {"mode": "manual", "drafts": True})
        with pytest.raises(ThmError) as err:
            agent.generate(world.slug, world.image)
        assert err.value.code in ("mode_changed", "inbox_behind")
        agent.inbox(world.slug)  # reads the change; the rules ride along
        assert "drafts ON" in agent.rules and agent.mode == "manual+drafts"
        agent.mode = "auto"  # an agent still on the old plan
        with pytest.raises(ThmError) as err:
            agent.generate(world.slug, world.image)
        assert err.value.code == "mode_changed"
        assert "drafts ON" in err.value.extra["rules"] and "Rules now" in err.value.detail


# -- stream: code that does not decide to stop ----------------------------------------


def test_stream_announces_open_notes_then_new_events_and_survives_the_server_going_away(tmp_path):
    world = seeded_world(tmp_path)
    with TestClient(_app(world, tmp_path, varying_launcher())) as http:
        agent = _live(http, world)
        slug, send = world.slug, _transport(http)
        down = {"on": False}

        def flaky(method, url, body, headers):
            if down["on"]:
                raise OSError("server restarting")
            return send(method, url, body, headers)

        cli.save_state(slug, session=agent.session, cursor=agent.cursor, mode=agent.mode)
        sleeps = []
        gen = ThmClient(BASE, transport=flaky).event_stream(
            {slug: agent.cursor}, modes={slug: agent.mode}, poll_s=0, remind_s=3600, sleep=sleeps.append
        )
        first = next(gen)  # the kickoff note was read but never answered: still owed, announced at start
        assert f"[{slug}] OPEN NOTE" in first and "go" in first

        down["on"] = True  # the server restarts: the stream waits it out instead of ending
        _user_post(http, slug, "post_message", {"text": "try a wider shot", "kind": "user"})
        _user_post(http, slug, "set_session_mode", {"mode": "manual"})
        down["on"] = False
        lines = _take(gen, 2)
        assert any("USER" in ln and "try a wider shot" in ln for ln in lines)
        assert any("MODE CHANGED media cards -> manual" in ln and "Rules now" in ln for ln in lines)
        assert sleeps, "the outage was waited out with a sleep, not an exception"


def test_stream_reminds_while_a_note_stays_unanswered(tmp_path):
    world = seeded_world(tmp_path)
    with TestClient(_app(world, tmp_path, varying_launcher())) as http:
        agent = _live(http, world)
        slug = world.slug
        clock = {"t": 0.0}
        gen = ThmClient(BASE, transport=_transport(http)).event_stream(
            {slug: agent.cursor}, modes={slug: agent.mode}, poll_s=0, remind_s=600,
            sleep=lambda s: clock.__setitem__("t", clock["t"] + 301), clock=lambda: clock["t"],
        )
        assert "OPEN NOTE" in next(gen)
        assert "STILL OPEN, unanswered" in next(gen)  # nothing new happened, and the stream still speaks up
        note = agent.open_notes(slug)[0]["id"]
        agent.answer_notes(slug, [note], "done")
        stopped = {"on": False}
        gen2 = ThmClient(BASE, transport=_transport(http)).event_stream(
            {slug: agent.inbox(slug)[1]}, modes={slug: agent.mode}, poll_s=0, remind_s=600, sleep=lambda s: None, should_stop=lambda: stopped["on"]
        )
        stopped["on"] = True
        assert list(gen2) == []  # answered: nothing to say


# -- relay: the supervisor feeds the agent --------------------------------------------


class _FakeClient:
    def __init__(self, lines):
        self.lines = lines

    def event_stream(self, cursors, *, modes, sessions, poll_s, remind_s, should_stop):
        for line in self.lines:
            yield line


def test_relay_delivers_events_as_stream_json_user_turns(tmp_path):
    written = []
    done = threading.Event()

    def write(b):
        written.append(b)
        done.set()

    relay.run_relay(
        BASE, write, lambda: done.is_set(), client=_FakeClient(["[p] USER m_1: wider", "[p] MODE CHANGED a -> b"]),
        state_dir=tmp_path / "none", grace_s=0.2,
    )
    msg = json.loads(written[0])
    assert msg["type"] == "user" and msg["message"]["role"] == "user"
    text = msg["message"]["content"]
    assert "USER m_1: wider" in text and "MODE CHANGED a -> b" in text  # events that landed together are one turn
    assert written[0].endswith(b"\n")


def test_relay_ends_when_the_agent_pipe_closes(tmp_path):
    def broken(_):
        raise BrokenPipeError

    relay.run_relay(BASE, broken, lambda: False, client=_FakeClient(["[p] USER m_1: hi"]), state_dir=tmp_path / "none", grace_s=0.0)


def test_relay_reads_the_cli_saved_cursors(tmp_path):
    (tmp_path / "proj.json").write_text(json.dumps({"cursor": 7, "mode": "auto"}), encoding="utf-8")
    assert relay.saved_state(tmp_path) == ({"proj": 7}, {"proj": "auto"})


# -- the user's names for modes ---------------------------------------------------------


def test_the_agent_is_shown_the_panels_mode_names(tmp_path, capsys):
    from thm_client import MODE_LABELS, mode_label
    from thm_core.commands import MODE_LABELS as CORE_LABELS, mode_label as core_label

    assert MODE_LABELS == CORE_LABELS
    assert mode_label("image_review+drafts") == core_label("image_review+drafts") == "media cards, draft mode"
    world = seeded_world(tmp_path)
    with TestClient(_app(world, tmp_path, varying_launcher())) as http:
        agent = _live(http, world, mode="image_review")
        cli.save_state(world.slug, session=agent.session, cursor=agent.cursor, mode=agent.mode)
        send = _transport(http)
        for argv in (["inbox"], ["sessions"], ["resume"]):
            rc = cli.main(["--server", BASE, "--project", world.slug, *argv], transport=send)
            out = capsys.readouterr().out
            assert rc == 0 and "image_review" not in out and "media cards" in out, (argv, out)


# -- listening, open notes, QC owed, card replies ----------------------------------------


def _landed_take(http, agent, world):
    """A render that landed on an open card in a review mode: (change id, media id)."""
    queued = agent.generate(world.slug, world.image)
    gen = agent.wait_generation(world.slug, queued["generation"]["id"], poll_s=0.01, timeout_s=10)
    return queued["change"]["id"], gen["outputs"][0]


def _answer_all(agent, slug):
    ids = [m["id"] for m in agent.open_notes(slug)]
    if ids:
        agent.answer_notes(slug, ids, "read")


def test_a_stream_poll_is_a_listener_and_keeps_the_session_attended(tmp_path):
    from thm_server import agent_activity

    world = seeded_world(tmp_path)
    with TestClient(_app(world, tmp_path, varying_launcher())) as http:
        agent = _live(http, world)
        slug = world.slug
        assert http.get("/api/agent/status").json()["listening_s"] is None
        gen = ThmClient(BASE, transport=_transport(http)).event_stream({slug: agent.cursor}, sessions={slug: agent.session}, poll_s=0, sleep=lambda s: None)
        next(gen)
        assert http.get("/api/agent/status").json()["listening_s"] <= 5
        # polled as the session: even long after the last other call, the session is not gone
        _age(http.app.state.thm.agent_activity[slug], agent_activity.GONE_S + 1)
        next(ThmClient(BASE, transport=_transport(http)).event_stream({slug: agent.cursor}, sessions={slug: agent.session}, poll_s=0, sleep=lambda s: None))  # a poll, as the session
        assert http.get(f"/api/projects/{slug}/agent/activity").json()["gone"] is False


def _age(act, seconds):
    act.at -= seconds
    for k in act.sessions:
        act.sessions[k] -= seconds


def test_a_post_over_an_open_note_is_refused_unless_it_names_the_note(tmp_path):
    world = seeded_world(tmp_path)
    with TestClient(_app(world, tmp_path, varying_launcher())) as http:
        agent = _live(http, world)
        slug = world.slug
        with pytest.raises(ThmError) as err:
            agent.post_message(slug, "moving on")
        assert err.value.code == "notes_open" and err.value.extra["notes"][0]["text"] == "go"
        note = agent.open_notes(slug)[0]["id"]
        with pytest.raises(ThmError) as err:
            agent.post_message(slug, "moving on", answers=["msg_nope"])
        assert err.value.code in ("notes_open", "unknown_id")  # a note that is not the open one does not close it
        agent.post_message(slug, "on it", answers=[note])
        assert agent.open_notes(slug) == []
        agent.post_message(slug, "nothing open now")  # unchanged once nothing is owed


def test_a_landed_take_is_qc_owed_until_the_agent_marks_it(tmp_path):
    world = seeded_world(tmp_path)
    with TestClient(_app(world, tmp_path, varying_launcher())) as http:
        agent = _live(http, world, mode="image_review")
        slug = world.slug
        _answer_all(agent, slug)
        _, take = _landed_take(http, agent, world)
        owed = http.get(f"/api/projects/{slug}/inbox", params={"cursor": 0}).json()["qc_owed"]
        assert [q["media"] for q in owed] == [take]
        gen = ThmClient(BASE, transport=_transport(http)).event_stream({slug: agent.inbox(slug)[1]}, sessions={slug: agent.session}, poll_s=0, remind_s=3600, sleep=lambda s: None)
        assert f"TAKE LANDED, QC OWED {take}" in next(gen)
        agent.command(slug, "mark_take", {"media": take, "status": "pass", "note": "clean"})
        assert http.get(f"/api/projects/{slug}/inbox", params={"cursor": 0}).json()["qc_owed"] == []


def test_a_reply_on_a_take_card_needs_a_verdict_and_the_users_fail_stands(tmp_path):
    world = seeded_world(tmp_path)
    with TestClient(_app(world, tmp_path, varying_launcher())) as http:
        agent = _live(http, world, mode="image_review")
        slug = world.slug
        _answer_all(agent, slug)
        change, take = _landed_take(http, agent, world)
        agent.command(slug, "mark_take", {"media": take, "status": "pass", "note": "clean"})
        r = http.post(f"/api/projects/{slug}/changes/{change}/decision", json={"action": "reply", "note": "hand distorted, fix that"})
        assert r.status_code == 200, r.text
        agent.inbox(slug)
        reply = agent.open_notes(slug)[0]
        # the post cannot name it, and a plain answer is refused: their words are a verdict
        with pytest.raises(ThmError) as err:
            agent.post_message(slug, "I see no distortion", answers=[reply["id"]])
        assert err.value.code == "verdict_required"
        with pytest.raises(ThmError) as err:
            agent.answer_notes(slug, [reply["id"]], "looked again")
        assert err.value.code == "verdict_required"
        agent.answer_notes(slug, [reply["id"]], "failed it, re-rendering", verdict="fail")
        media = http.get(f"/api/projects/{slug}/feed").json()
        qc = next(e["media"]["qc"] for e in media["entries"] if e.get("change") and e["change"]["id"] == change and e.get("media"))
        assert qc["status"] == "fail" and qc["by"] == "user" and "hand distorted" in qc["note"]
        # the card is still the user's (replied), and the agent cannot pass over their fail
        assert http.get(f"/api/projects/{slug}/changes/{change}").json()["decision"]["status"] == "replied"
        with pytest.raises(ThmError) as err:
            agent.command(slug, "mark_take", {"media": take, "status": "pass", "note": "looks fine to me"})
        assert err.value.code == "user_failed"


def test_a_keep_it_reply_passes_the_take_with_a_verdict(tmp_path):
    world = seeded_world(tmp_path)
    with TestClient(_app(world, tmp_path, varying_launcher())) as http:
        agent = _live(http, world, mode="image_review")
        slug = world.slug
        _answer_all(agent, slug)
        change, take = _landed_take(http, agent, world)
        http.post(f"/api/projects/{slug}/changes/{change}/decision", json={"action": "reply", "note": "good, add a sound effect"})
        agent.inbox(slug)
        note = agent.open_notes(slug)[0]["id"]
        agent.answer_notes(slug, [note], "approved; adding the sound effect", verdict="pass")
        assert http.get(f"/api/projects/{slug}/changes/{change}").json()["decision"]["status"] == "approved"


def test_a_note_typed_over_an_old_take_is_flagged_when_a_newer_one_exists(tmp_path):
    world = seeded_world(tmp_path)
    with TestClient(_app(world, tmp_path, varying_launcher())) as http:
        agent = _live(http, world, mode="image_review")
        slug = world.slug
        _answer_all(agent, slug)
        _, newest = _landed_take(http, agent, world)  # the seeded take is older, now on screen
        r = http.post(f"/api/projects/{slug}/commands/post_message", json={"text": "no, that is the one I failed", "context": {"bin": world.image, "media": world.take}})
        assert r.status_code == 200, r.text
        hint = r.json()["messages"][0]["context"]["hint"]
        assert newest in hint and "newest" in hint
        out = cli.describe_messages(r.json()["messages"], slug)
        assert "WATCH:" in out
        # on the newest take there is nothing to flag
        r = http.post(f"/api/projects/{slug}/commands/post_message", json={"text": "fine", "context": {"bin": world.image, "media": newest}})
        assert r.json()["messages"][0]["context"]["hint"] == ""
