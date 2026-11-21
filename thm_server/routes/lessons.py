"""The lesson log over HTTP: server-wide, not under a project.

The agent files a lesson when a take teaches it something (``POST /api/lessons``) and says so
again when the same thing shows up elsewhere (``.../sighting``). Moving a lesson to ``proven``,
``promoted`` or ``retired`` is the user's (a promotion review); the agent may reword and
re-aim its own candidates. A private project is never named in the log.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict
from starlette.concurrency import run_in_threadpool

from thm_core import workflow_models as wm
from thm_core.lessons import AXES, RUNGS, STATUSES, Lesson, LessonLog, LessonRefused, lessons_path

from ..deps import ServerState, actor_context, is_private, state
from ..errors import ApiError

router = APIRouter(prefix="/api/lessons", tags=["lessons"])

REFUSED_STATUS = {"unknown_lesson": 404, "duplicate_lesson": 409, "lesson_retired": 409}


class LessonIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    axis: str
    observation: str
    rule: str
    model: str = ""
    workflow: str = ""
    rung: str = "any"
    target: str = ""
    project: str = ""
    evidence: list[str] = []


class SightingIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    project: str = ""
    evidence: list[str] = []
    note: str = ""


class LessonSetIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str | None = None
    target: str | None = None
    rule: str | None = None
    axis: str | None = None
    model: str | None = None
    note: str | None = None


class LessonSummary(BaseModel):
    candidate: int = 0
    proven: int = 0
    promoted: int = 0
    retired: int = 0
    total: int = 0
    review_due: bool = False  # enough proven lessons are waiting that a promotion review is worth the user's time
    axes: list[str] = list(AXES)
    rungs: list[str] = list(RUNGS)
    statuses: list[str] = list(STATUSES)
    models: list[str] = [m.id for m in wm.MODELS]


class LessonOut(Lesson):
    """A lesson as written, with ``review_due`` on the answer to a write: when it is true the
    agent tells the user once (the server will not say it again until more are waiting)."""

    review_due: bool = False


def log_for(st: ServerState) -> LessonLog:
    return LessonLog(lessons_path(Path(st.settings.projects_dir)))


def _refuse(exc: LessonRefused) -> ApiError:
    return ApiError(REFUSED_STATUS.get(exc.code, 422), exc.code, exc.detail)


def _not_private(st: ServerState, project: str) -> None:
    if project and is_private(st, project):
        raise ApiError(403, "private_project", "a private project is never named in the lesson log: file the lesson without the project and its media")


def _answer(log: LessonLog, lesson: Lesson, *, agent: bool) -> LessonOut:
    due = bool(log.summary()["review_due"])
    if due and agent:
        log.mark_nudged()
    return LessonOut(**lesson.model_dump(), review_due=due and agent)


@router.get("", response_model=list[Lesson])
async def list_lessons(
    request: Request, model: str | None = None, status: str | None = None, axis: str | None = None,
    target: str | None = None, project: str | None = None, q: str | None = None,
):
    st = state(request)
    if project:
        _not_private(st, project)
    return await run_in_threadpool(lambda: log_for(st).list(model=model, status=status, axis=axis, target=target, project=project, text=q))


@router.get("/summary", response_model=LessonSummary)
async def lessons_summary(request: Request):
    return LessonSummary(**await run_in_threadpool(lambda: log_for(state(request)).summary()))


@router.get("/{lesson_id}", response_model=Lesson)
async def get_lesson(lesson_id: str, request: Request):
    try:
        return await run_in_threadpool(lambda: log_for(state(request)).get(lesson_id))
    except LessonRefused as exc:
        raise _refuse(exc) from None


@router.post("", response_model=LessonOut)
async def add_lesson(body: LessonIn, request: Request):
    st = state(request)
    ctx = actor_context(request)
    _not_private(st, body.project)

    def run() -> LessonOut:
        log = log_for(st)
        lesson = log.add(
            axis=body.axis, observation=body.observation, rule=body.rule, model=body.model.strip(), workflow=body.workflow,
            rung=body.rung, target=body.target.strip(), project=body.project.strip(), evidence=body.evidence, by=ctx.actor,
        )
        return _answer(log, lesson, agent=ctx.actor == "agent")

    try:
        return await run_in_threadpool(run)
    except LessonRefused as exc:
        raise _refuse(exc) from None


@router.post("/{lesson_id}/sighting", response_model=LessonOut)
async def add_sighting(lesson_id: str, body: SightingIn, request: Request):
    st = state(request)
    ctx = actor_context(request)
    _not_private(st, body.project)

    def run() -> LessonOut:
        log = log_for(st)
        lesson = log.sight(lesson_id, project=body.project.strip(), evidence=body.evidence, note=body.note)
        return _answer(log, lesson, agent=ctx.actor == "agent")

    try:
        return await run_in_threadpool(run)
    except LessonRefused as exc:
        raise _refuse(exc) from None


@router.post("/{lesson_id}", response_model=Lesson)
async def set_lesson(lesson_id: str, body: LessonSetIn, request: Request):
    st = state(request)
    ctx = actor_context(request)
    if ctx.actor == "agent" and body.status is not None:
        raise ApiError(403, "wrong_actor", "a lesson's status is the user's to change, in a promotion review; you file lessons and sightings")

    def run() -> Lesson:
        log = log_for(st)
        if ctx.actor == "agent" and log.get(lesson_id).status in ("promoted", "retired"):
            raise LessonRefused("lesson_closed", f"{lesson_id} has been reviewed; file a new lesson rather than editing it")
        return log.set(lesson_id, status=body.status, target=body.target, rule=body.rule, axis=body.axis, model=body.model, note=body.note)  # type: ignore[arg-type]

    try:
        return await run_in_threadpool(run)
    except LessonRefused as exc:
        raise _refuse(exc) from None
