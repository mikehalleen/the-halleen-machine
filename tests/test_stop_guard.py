"""The Stop hook that keeps a THM agent chat from ending its turn with nothing listening."""

import importlib.util
import json
import urllib.error
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location("stop_guard", Path(__file__).resolve().parents[1] / "thm-agent" / "hooks" / "stop_guard.py")
guard = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(guard)


def _transcript(tmp_path, command=None, text=None):
    lines = []
    if text:
        lines.append({"type": "user", "message": {"role": "user", "content": text}})
    if command:
        lines.append({"type": "assistant", "message": {"role": "assistant", "content": [{"type": "tool_use", "name": "Bash", "input": {"command": command}}]}})
    path = tmp_path / "t.jsonl"
    path.write_text("\n".join(json.dumps(x) for x in lines), encoding="utf-8")
    return str(path)


def _server(monkeypatch, *, listening_s, projects):
    def get(path):
        return {"/api/agent/status": {"available": True, "listening_s": listening_s}, "/api/projects": projects}[path]

    monkeypatch.setattr(guard, "get", get)


LIVE = [{"slug": "a", "private": False, "agent_session": {"status": "live"}}]
CONNECT = "python thm-agent/cli.py --server http://127.0.0.1:8010 --project a connect --harness claude-code"


def test_blocks_a_thm_chat_with_a_live_session_and_no_listener(tmp_path, monkeypatch):
    _server(monkeypatch, listening_s=None, projects=LIVE)
    out = guard.verdict({"transcript_path": _transcript(tmp_path, CONNECT)})
    assert out["decision"] == "block" and "stream" in out["reason"] and "Monitor" in out["reason"]
    _server(monkeypatch, listening_s=300.0, projects=LIVE)
    assert guard.verdict({"transcript_path": _transcript(tmp_path, CONNECT)})["decision"] == "block"


def test_lets_the_stop_through_when_listening_or_not_a_thm_chat(tmp_path, monkeypatch):
    _server(monkeypatch, listening_s=3.0, projects=LIVE)
    assert guard.verdict({"transcript_path": _transcript(tmp_path, CONNECT)}) is None
    _server(monkeypatch, listening_s=None, projects=LIVE)
    # a chat that only talks about the CLI (a developer's) never ran connect
    assert guard.verdict({"transcript_path": _transcript(tmp_path, "grep connect thm-agent/cli.py", text="cli.py --project a connect --harness x")}) is None
    assert guard.verdict({"transcript_path": str(tmp_path / "missing.jsonl")}) is None
    assert guard.verdict({}) is None


def test_never_loops_and_ignores_private_or_idle_servers(tmp_path, monkeypatch):
    t = _transcript(tmp_path, CONNECT)
    _server(monkeypatch, listening_s=None, projects=LIVE)
    assert guard.verdict({"transcript_path": t, "stop_hook_active": True}) is None
    _server(monkeypatch, listening_s=None, projects=[{"slug": "p", "private": True, "agent_session": {"status": "live"}}])
    assert guard.verdict({"transcript_path": t}) is None  # the agent cannot see a private project
    _server(monkeypatch, listening_s=None, projects=[{"slug": "p", "private": False, "agent_session": {"status": "ended"}}])
    assert guard.verdict({"transcript_path": t}) is None


def test_fails_open_when_the_server_is_unreachable(tmp_path, monkeypatch):
    def boom(path):
        raise urllib.error.URLError("down")

    monkeypatch.setattr(guard, "get", boom)
    assert guard.verdict({"transcript_path": _transcript(tmp_path, CONNECT)}) is None
