"""The agent's report: it stopped with its goal reached. A card with no buttons that waits on the
user (the yellow count, like a blocker) until they have had it on screen (``ack_report``) or
have answered with a note."""

import pytest

from thm_core import CommandContext, CommandRefused, execute
from thm_core.commands import AckReport, PostMessage
from thm_core_fixtures import USER, live_session, make_env, make_project, make_store
from thm_server.derive import current_report


@pytest.fixture
def world(tmp_path):
    store = make_store(tmp_path)
    p = make_project(store)
    live_session(p)
    return store, p, make_env(tmp_path)


def agent(store, p):
    return CommandContext(actor="agent", inbox_cursor=store.message_cursor(p))


def refused(code, fn):
    with pytest.raises(CommandRefused) as exc:
        fn()
    assert exc.value.code == code, f"expected {code}, got {exc.value.code}: {exc.value.detail}"
    return exc.value


def report(store, p, env, text="Three takes; take 3 is the pick", why="your goal is met: take 3 passes every line"):
    return execute(store, p, PostMessage(text=text, kind="report", why=why), agent(store, p), env=env).messages[0]


def test_a_report_says_what_and_why_and_waits_until_seen(world):
    store, p, env = world
    msg = report(store, p, env)
    assert (msg.kind, msg.text, msg.note) == ("report", "Three takes; take 3 is the pick", "your goal is met: take 3 passes every line")
    assert current_report(p, store.read_messages(p)).id == msg.id
    execute(store, p, AckReport(message=msg.id), USER, env=env)
    assert p.agent_session.report_seen == msg.id
    assert current_report(p, store.read_messages(p)) is None
    # nothing in the feed for having seen it
    assert [m.kind for m in store.read_messages(p)] == ["report"]
    # a later report waits again
    again = report(store, p, env, text="Recut with the new ending")
    assert current_report(p, store.read_messages(p)).id == again.id


def test_a_note_after_the_report_answers_it(world):
    store, p, env = world
    report(store, p, env)
    execute(store, p, PostMessage(text="nice, now a version in 16:9"), USER, env=env)
    assert current_report(p, store.read_messages(p)) is None


def test_report_refusals(world):
    store, p, env = world
    refused("bad_value", lambda: execute(store, p, PostMessage(text="done", kind="report"), agent(store, p), env=env))
    refused("bad_value", lambda: execute(store, p, PostMessage(text="done", kind="report", why="  "), agent(store, p), env=env))
    refused("bad_value", lambda: execute(store, p, PostMessage(text="hello", kind="agent", why="because"), agent(store, p), env=env))
    refused("wrong_actor", lambda: execute(store, p, PostMessage(text="done", kind="report", why="x"), USER, env=env))
    msg = report(store, p, env)
    refused("wrong_actor", lambda: execute(store, p, AckReport(message=msg.id), agent(store, p), env=env))
    refused("unknown_id", lambda: execute(store, p, AckReport(message="msg_nope"), USER, env=env))


def test_an_ended_session_owes_no_report(world):
    store, p, env = world
    report(store, p, env)
    p.agent_session.status = "ended"
    assert current_report(p, store.read_messages(p)) is None
