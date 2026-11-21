"""The lesson log: what the agent learned on real takes, one record per lesson, with a status.

A lesson is an observation plus the rule it suggests, filed against a model and an axis and
aimed at the place in the skill the rule would live (``target``). It is server-wide, not a
project record: the point is that a lesson from one project reaches the next.

    candidate   seen once
    proven      seen on a second project, or confirmed by the user
    promoted    written into its target; the skill file cites the id
    retired     no longer applies (the model is gone, or the rule was wrong)

The file is append-only JSONL. Each line is the whole lesson as of that write; the last line
for an id wins. A line with ``"meta"`` is the log's own bookkeeping (the review nudge).
Nothing here knows about projects or privacy: the server route decides what may be recorded.
"""

from __future__ import annotations

import json
import re
import threading
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from .ids import utc_now

LESSONS_DIRNAME = "_agent"
LESSONS_FILENAME = "lessons.jsonl"

Status = Literal["candidate", "proven", "promoted", "retired"]
STATUSES: tuple[str, ...] = ("candidate", "proven", "promoted", "retired")

# The shot spec's fields (doctrine/filmmaking.md), then what a take can also fail or pass on,
# then how the agent works. A closed set, so a review can group by it.
SHOT_AXES: tuple[str, ...] = ("size", "angle", "headroom", "lead_room", "screen_direction", "eyeline", "movement", "count")
AXES: tuple[str, ...] = SHOT_AXES + (
    "performance", "identity", "continuity", "motion", "look", "text", "audio", "prompt", "workflow", "process",
)
RUNGS: tuple[str, ...] = ("draft", "hold", "full", "any")

LESSON_ID_RE = re.compile(r"^L\d{4,}$")
# where a rule may live: a file in the skill (with an optional #section), the sibling
# performance skill, or a workflow's enhancer system prompt
TARGET_RE = re.compile(r"^(?:(?:doctrine|recipes)/[A-Za-z0-9._/\-]+\.md|SKILL\.md|[a-z\-]+\.md|\.\./thm-performance/SKILL\.md)(?:#[A-Za-z0-9._\- ]+)?$|^system-prompt:[A-Za-z0-9._\-]+$")

# how many proven lessons must be waiting before the agent is told a review is worth the
# user's time, and how many more before it is told again
REVIEW_THRESHOLD = 5

_LOCK = threading.Lock()


class LessonRefused(Exception):
    """A lesson write that does not fit; ``code`` is the machine-readable reason."""

    def __init__(self, code: str, detail: str):
        super().__init__(detail)
        self.code = code
        self.detail = detail


class Sighting(BaseModel):
    """One time the lesson showed up: where, and the takes that show it."""

    model_config = ConfigDict(extra="ignore")

    ts: str = ""
    project: str = ""
    evidence: list[str] = Field(default_factory=list)  # media ids
    note: str = ""


class Lesson(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    ts: str = ""
    updated: str = ""
    by: str = "agent"  # who filed it: agent | user
    model: str = ""  # a workflow_models id; "" = not about one model
    workflow: str = ""  # the workflow name at the time, for the record only
    axis: str
    rung: str = "any"
    observation: str
    rule: str
    target: str = ""
    status: Status = "candidate"
    sightings: list[Sighting] = Field(default_factory=list)
    note: str = ""  # the reviewer's words at a promotion or a retirement

    @property
    def projects(self) -> list[str]:
        seen: list[str] = []
        for s in self.sightings:
            if s.project and s.project not in seen:
                seen.append(s.project)
        return seen


def lessons_path(projects_dir: Path | str) -> Path:
    return Path(projects_dir) / LESSONS_DIRNAME / LESSONS_FILENAME


def _clean(text: Any, limit: int) -> str:
    return " ".join(str(text or "").split())[:limit]


def _check_fields(*, axis: str, rung: str, target: str, model: str) -> None:
    if axis not in AXES:
        raise LessonRefused("bad_axis", f"axis must be one of: {' '.join(AXES)}")
    if rung not in RUNGS:
        raise LessonRefused("bad_rung", f"rung must be one of: {' '.join(RUNGS)}")
    if target and not TARGET_RE.match(target):
        raise LessonRefused(
            "bad_target",
            "target names where the rule would live: doctrine/<file>.md, recipes/<model>.md, SKILL.md, "
            "../thm-performance/SKILL.md (each with an optional #section), or system-prompt:<workflow>",
        )
    if model and not re.match(r"^[a-z0-9][a-z0-9.\-]{0,39}$", model):
        raise LessonRefused("bad_model", "model is a model id as `guide <workflow>` prints it (minimax-h3, ltx-2.5), or empty")


class LessonLog:
    """Reads and appends ``lessons.jsonl``. Stateless between calls: every read folds the file,
    so the server and a developer's review tool can share it."""

    def __init__(self, path: Path | str):
        self.path = Path(path)

    # -- reading ------------------------------------------------------------------

    def _lines(self) -> list[dict]:
        try:
            raw = self.path.read_text(encoding="utf-8")
        except OSError:
            return []
        out = []
        for line in raw.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue  # a torn line never takes the log down
            if isinstance(row, dict):
                out.append(row)
        return out

    def _fold(self) -> tuple[dict[str, Lesson], dict]:
        lessons: dict[str, Lesson] = {}
        meta: dict = {}
        for row in self._lines():
            if "meta" in row:
                meta[str(row["meta"])] = row
                continue
            try:
                lesson = Lesson.model_validate(row)
            except Exception:
                continue
            lessons[lesson.id] = lesson
        return lessons, meta

    def all(self) -> list[Lesson]:
        return list(self._fold()[0].values())

    def get(self, lesson_id: str) -> Lesson:
        lesson = self._fold()[0].get(lesson_id)
        if lesson is None:
            raise LessonRefused("unknown_lesson", f"no lesson {lesson_id}")
        return lesson

    def list(
        self, *, model: str | None = None, status: str | None = None, axis: str | None = None,
        target: str | None = None, project: str | None = None, text: str | None = None,
    ) -> list[Lesson]:
        out = []
        needle = (text or "").strip().lower()
        for lesson in self.all():
            if model is not None and lesson.model != model:
                continue
            if status is not None and lesson.status != status:
                continue
            if axis is not None and lesson.axis != axis:
                continue
            if target is not None and not lesson.target.startswith(target):
                continue
            if project is not None and project not in lesson.projects:
                continue
            if needle and needle not in f"{lesson.observation} {lesson.rule}".lower():
                continue
            out.append(lesson)
        return out

    def summary(self) -> dict:
        lessons, meta = self._fold()
        counts = {s: 0 for s in STATUSES}
        for lesson in lessons.values():
            counts[lesson.status] += 1
        # how many were waiting when the agent was last told; a promotion or a retirement
        # (a review happened) puts it back to 0
        nudged = int((meta.get("nudged") or {}).get("proven") or 0)
        waiting = counts["proven"]
        return {**counts, "total": len(lessons), "review_due": waiting >= REVIEW_THRESHOLD and waiting >= nudged + (REVIEW_THRESHOLD if nudged else 0)}

    # -- writing ------------------------------------------------------------------

    def _append(self, row: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    def _write(self, lesson: Lesson) -> Lesson:
        lesson.updated = utc_now()
        self._append(lesson.model_dump())
        return lesson

    def add(
        self, *, axis: str, observation: str, rule: str, model: str = "", workflow: str = "", rung: str = "any",
        target: str = "", project: str = "", evidence: list[str] | None = None, by: str = "agent",
        status: Status = "candidate", note: str = "", ts: str | None = None,
    ) -> Lesson:
        observation = _clean(observation, 600)
        rule = _clean(rule, 600)
        if not observation:
            raise LessonRefused("observation_required", "say what happened on the take, in a sentence")
        if not rule:
            raise LessonRefused("rule_required", "say the rule the next session should follow, in a sentence")
        _check_fields(axis=axis, rung=rung, target=target, model=model)
        with _LOCK:
            lessons, _ = self._fold()
            for old in lessons.values():
                if old.rule.lower() == rule.lower() and old.model == model and old.status != "retired":
                    raise LessonRefused("duplicate_lesson", f"{old.id} already says this for {model or 'every model'}: add a sighting to it (lesson again {old.id})")
            number = max([int(k[1:]) for k in lessons if LESSON_ID_RE.match(k)] or [0]) + 1
            now = ts or utc_now()
            lesson = Lesson(
                id=f"L{number:04d}", ts=now, by=by, model=model, workflow=_clean(workflow, 120), axis=axis, rung=rung,
                observation=observation, rule=rule, target=target, status=status, note=_clean(note, 400),
                sightings=[Sighting(ts=now, project=project, evidence=list(evidence or [])[:12])] if (project or evidence) else [],
            )
            return self._write(lesson)

    def sight(self, lesson_id: str, *, project: str = "", evidence: list[str] | None = None, note: str = "") -> Lesson:
        """The lesson showed up again. A second project makes a candidate ``proven``."""
        with _LOCK:
            lesson = self.get(lesson_id)
            if lesson.status == "retired":
                raise LessonRefused("lesson_retired", f"{lesson_id} is retired ({lesson.note or 'no reason given'}); file a new lesson if it is true again")
            lesson.sightings.append(Sighting(ts=utc_now(), project=project, evidence=list(evidence or [])[:12], note=_clean(note, 300)))
            if lesson.status == "candidate" and len(lesson.projects) >= 2:
                lesson.status = "proven"
            return self._write(lesson)

    def set(
        self, lesson_id: str, *, status: Status | None = None, target: str | None = None, rule: str | None = None,
        axis: str | None = None, model: str | None = None, note: str | None = None,
    ) -> Lesson:
        with _LOCK:
            lesson = self.get(lesson_id)
            if rule is not None:
                rule = _clean(rule, 600)
                if not rule:
                    raise LessonRefused("rule_required", "a lesson keeps a rule")
                lesson.rule = rule
            if axis is not None:
                lesson.axis = axis
            if model is not None:
                lesson.model = model
            if target is not None:
                lesson.target = target
            _check_fields(axis=lesson.axis, rung=lesson.rung, target=lesson.target, model=lesson.model)
            if status is not None:
                if status not in STATUSES:
                    raise LessonRefused("bad_status", f"status must be one of: {' '.join(STATUSES)}")
                if status == "promoted" and not lesson.target:
                    raise LessonRefused("target_required", "a promoted lesson names the file its rule was written into")
                lesson.status = status
            if note is not None:
                lesson.note = _clean(note, 400)
            written = self._write(lesson)
            if status in ("promoted", "retired"):
                self._append({"meta": "nudged", "proven": 0, "ts": utc_now()})  # a review happened
            return written

    def mark_nudged(self) -> None:
        """The agent was just told a review is due: do not tell it again until more are waiting."""
        with _LOCK:
            waiting = sum(1 for lesson in self.all() if lesson.status == "proven")
            self._append({"meta": "nudged", "proven": waiting, "ts": utc_now()})
