"""Claude Code ``Stop`` hook: a THM agent chat may not end its turn while nothing listens for notes.

The chat agent used to be told, in prose, to keep a watcher running. When it ended its turn (a
final reply, a long job) nothing was listening and the user's next note sat unanswered until they
prodded. This hook is the harness's check, not the agent's: when the chat is a THM agent session
(its transcript shows a ``cli.py ... connect`` call) and the server says a live session exists
with nothing polling for notes, the stop is refused with the instruction to start ``cli.py stream``
as a persistent background Monitor.

It never gets in the way of anything else: any other chat (a developer's, this repo's own) passes
untouched, any error or unreachable server lets the stop through, and a second stop in a row
(``stop_hook_active``) is always allowed so it cannot loop. Reads only; changes nothing.
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request

SERVER = os.environ.get("THM_SERVER") or "http://127.0.0.1:8010"
LISTEN_STALE_S = 30.0
# the CLI invocation that makes a chat a THM agent: cli.py, options, then the connect verb
CONNECT = re.compile(r"cli\.py\s+(?:--\S+\s+\S+\s+)*connect\b")


def ran_connect(transcript_path: str) -> bool:
    """True when this chat itself ran the CLI's connect verb: looked at as tool calls only, so
    text that merely mentions it (a file read, a pasted note) never counts."""
    try:
        with open(transcript_path, encoding="utf-8") as fh:
            for line in fh:
                if "connect" not in line:
                    continue
                try:
                    entry = json.loads(line)
                except ValueError:
                    continue
                content = (entry.get("message") or {}).get("content")
                if not isinstance(content, list):
                    continue
                for item in content:
                    if isinstance(item, dict) and item.get("type") == "tool_use":
                        cmd = (item.get("input") or {}).get("command")
                        if isinstance(cmd, str) and CONNECT.search(cmd):
                            return True
    except OSError:
        return False
    return False


def get(path: str):
    with urllib.request.urlopen(SERVER + path, timeout=3.0) as r:
        return json.loads(r.read().decode("utf-8"))


def verdict(data: dict) -> dict | None:
    """The block decision, or None to let the stop through."""
    if data.get("stop_hook_active"):
        return None
    path = data.get("transcript_path")
    if not path or not ran_connect(path):
        return None
    try:
        status = get("/api/agent/status")
        projects = get("/api/projects")
    except (urllib.error.URLError, OSError, ValueError):
        return None
    live = [p for p in projects if not p.get("private") and (p.get("agent_session") or {}).get("status") == "live"]
    if not live:
        return None
    listening = status.get("listening_s")
    if listening is not None and listening <= LISTEN_STALE_S:
        return None
    return {
        "decision": "block",
        "reason": (
            "Nothing is listening for the user's notes (a live session exists and no stream or watch has polled in "
            f"{'a while' if listening is None else f'{int(listening)}s'}). Before you stop, start "
            f"`venv/Scripts/python.exe thm-agent/cli.py --server {SERVER} stream` as a persistent background "
            "Monitor (Monitor tool, persistent), confirm it is running, then finish. Each line it prints is a note, "
            "a mode change, a landed take owing QC or another event: handle it as it arrives."
        ),
    }


def main() -> int:
    try:
        data = json.load(sys.stdin)
        out = verdict(data if isinstance(data, dict) else {})
    except Exception:  # noqa: BLE001 -- a guard must never be the thing that breaks a chat
        return 0
    if out:
        print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
