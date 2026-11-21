"""Push server events into the headless agent's stdin, so notes reach it without it asking.

The agent used to poll: re-run ``watch`` in a loop, by its own choice. Anything that made it stop
(a long task, a final message, a missed re-arm) left notes unheard until someone prodded it.
This relay is code, not an instruction: it runs ``ThmClient.event_stream`` (which never returns
and never raises) in a thread and writes each batch of events to the agent as one user turn in
``claude -p --input-format stream-json``. The agent never has to decide to keep listening.

Events queue in the pipe while the agent is mid-turn and are delivered between turns. When the
child is replaced, the next relay starts from the saved cursors and announces every open note
again, so a restart drops nothing.
"""

from __future__ import annotations

import json
import queue
import sys
import threading
import time
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent.parent
AGENT_DIR = ROOT / "thm-agent"
STATE_DIR = AGENT_DIR / ".state"

HEADER = (
    "THM EVENT from the server (delivered by the supervisor; you do not need to watch). "
    "Handle each in the app as your instructions say: read the inbox for the project, answer notes there, "
    "and obey the [state ...] line of every CLI call. Events:\n"
)


def user_turn(text: str) -> bytes:
    """One stream-json user message, as the claude CLI reads it on stdin."""
    return (json.dumps({"type": "user", "message": {"role": "user", "content": text}}, ensure_ascii=True) + "\n").encode("ascii")


def saved_state(state_dir: Path = STATE_DIR) -> tuple[dict, dict]:
    """Per-project inbox cursor and last-seen mode the CLI saved, so the stream starts where the agent was."""
    cursors, modes = {}, {}
    if state_dir.is_dir():
        for path in state_dir.glob("*.json"):
            try:
                st = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            cursors[path.stem] = st.get("cursor")
            modes[path.stem] = st.get("mode")
    return cursors, modes


def saved_sessions(state_dir: Path = STATE_DIR) -> dict:
    """The session id the CLI saved per project: the stream's polls are heard as that session."""
    out = {}
    if state_dir.is_dir():
        for path in state_dir.glob("*.json"):
            try:
                out[path.stem] = json.loads(path.read_text(encoding="utf-8")).get("session")
            except (OSError, ValueError):
                continue
    return out


def run_relay(
    server: str,
    write: Callable[[bytes], None],
    should_stop: Callable[[], bool],
    *,
    client=None,
    state_dir: Path = STATE_DIR,
    poll_s: float = 3.0,
    remind_s: float = 600.0,
    grace_s: float = 1.0,
) -> None:
    """Blocks until ``should_stop`` or ``write`` fails (the child's stdin closed)."""
    if client is None:
        sys.path.insert(0, str(AGENT_DIR))
        from thm_client import ThmClient  # noqa: PLC0415

        client = ThmClient(server)
    cursors, modes = saved_state(state_dir)
    sessions = saved_sessions(state_dir)
    lines: "queue.Queue[str]" = queue.Queue()

    def pump() -> None:
        for line in client.event_stream(cursors, modes=modes, sessions=sessions, poll_s=poll_s, remind_s=remind_s, should_stop=should_stop):
            lines.put(line)

    threading.Thread(target=pump, name="thm-event-stream", daemon=True).start()
    while not should_stop():
        try:
            batch = [lines.get(timeout=0.5)]
        except queue.Empty:
            continue
        time.sleep(grace_s)  # events that landed together go to the agent as one turn
        while True:
            try:
                batch.append(lines.get_nowait())
            except queue.Empty:
                break
        try:
            write(user_turn(HEADER + "\n".join(batch)))
        except (OSError, ValueError):
            return
