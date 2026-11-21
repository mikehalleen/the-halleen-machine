"""The promotion review: read the lesson log, and move lessons into the skill.

A developer's tool, run in a Claude Code session on this repo, never by the THM agent (which
files lessons through `thm-agent/cli.py lesson` and cannot change their status). It reads
and appends the same `projects/_agent/lessons.jsonl` the server does, so the server need
not be running.

    python thm-agent/skill/tools/lessons.py review            # what is waiting, grouped by where it would land
    python thm-agent/skill/tools/lessons.py review --model minimax-h3
    python thm-agent/skill/tools/lessons.py show L0042
    python thm-agent/skill/tools/lessons.py prove L0042 --note "user confirmed"
    python thm-agent/skill/tools/lessons.py promote L0042 L0043 --note "recipes/minimax-h3.md, Proven"
    python thm-agent/skill/tools/lessons.py retire L0007 --note "model no longer offered"
    python thm-agent/skill/tools/lessons.py aim L0042 --target recipes/minimax-h3.md
    python thm-agent/skill/tools/lessons.py check              # promoted ids are cited in their targets; targets exist
    python thm-agent/skill/tools/lessons.py seed lessons.json  # add records from a JSON list (a one-off import)

The review itself is a conversation: `review` prints the list, the user says keep, drop or
reword per group, the developer writes the rule into the target file with the lesson id in
parentheses, then `promote` (which refuses until the id is in the file). Output is ASCII.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL_DIR = HERE.parent / "thm-agent"
REPO = HERE.parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from thm_core.config import load_core_settings  # noqa: E402
from thm_core.lessons import Lesson, LessonLog, LessonRefused, lessons_path  # noqa: E402


def ascii_(text: str) -> str:
    return str(text).encode("ascii", "replace").decode("ascii")


def default_log() -> Path:
    return lessons_path(load_core_settings().projects_dir)


def target_file(target: str) -> Path | None:
    """The skill file a target names, or None for a system prompt (which lives in a workflow)."""
    if not target or target.startswith("system-prompt:"):
        return None
    return (SKILL_DIR / target.split("#", 1)[0]).resolve()


def cited(lesson: Lesson) -> bool:
    path = target_file(lesson.target)
    if path is None or not path.is_file():
        return False
    return re.search(rf"\b{re.escape(lesson.id)}\b", path.read_text(encoding="utf-8", errors="replace")) is not None


def line(x: Lesson) -> str:
    where = ",".join(x.projects) or "-"
    return ascii_(f"  {x.id} {x.status:9} {x.model or 'any':13} {x.axis:16} x{max(len(x.sightings), 1)} [{where}]\n      rule: {x.rule}\n      saw:  {x.observation}")


def cmd_review(log: LessonLog, args) -> int:
    rows = [x for x in log.all() if x.status in ("candidate", "proven")]
    if args.model:
        rows = [x for x in rows if x.model == args.model]
    if args.axis:
        rows = [x for x in rows if x.axis == args.axis]
    if args.proven:
        rows = [x for x in rows if x.status == "proven"]
    if not rows:
        print("(nothing waiting)")
        return 0
    groups: dict[str, list[Lesson]] = {}
    for x in rows:
        groups.setdefault(x.target or "(no target yet)", []).append(x)

    def weight(x: Lesson) -> tuple:
        return (x.status != "proven", -len(x.projects), -len(x.sightings), x.id)

    order = sorted(groups, key=lambda t: (min(weight(x) for x in groups[t]), t))
    s = log.summary()
    print(ascii_(f"{len(rows)} waiting ({s['proven']} proven, {s['candidate']} candidate) in {len(groups)} places; proven and widely seen first\n"))
    for target in order:
        items = sorted(groups[target], key=weight)
        path = target_file(target)
        missing = "" if path is None or path.is_file() else "   <-- no such file"
        print(ascii_(f"{target}{missing}  ({len(items)})"))
        for x in items:
            print(line(x))
        print()
    return 0


def cmd_show(log: LessonLog, args) -> int:
    x = log.get(args.id)
    print(ascii_(json.dumps(x.model_dump(), indent=2, ensure_ascii=True)))
    return 0


def _each(log: LessonLog, ids: list[str], fn) -> int:
    rc = 0
    for lesson_id in ids:
        try:
            x = fn(lesson_id)
            print(ascii_(f"{x.id} -> {x.status}  {x.target}"))
        except LessonRefused as exc:
            print(ascii_(f"{lesson_id}: REFUSED {exc.code}: {exc.detail}"), file=sys.stderr)
            rc = 1
    return rc


def cmd_promote(log: LessonLog, args) -> int:
    def one(lesson_id: str) -> Lesson:
        x = log.get(lesson_id)
        if args.target:
            x = log.set(lesson_id, target=args.target)
        if not x.target:
            raise LessonRefused("target_required", "give --target: the file the rule was written into")
        if target_file(x.target) is not None and not cited(x) and not args.force:
            raise LessonRefused("not_cited", f"{x.target} does not mention {x.id}: write the rule into the file with ({x.id}) after it, then promote")
        return log.set(lesson_id, status="promoted", note=args.note)

    return _each(log, args.ids, one)


def cmd_status(status: str):
    def run(log: LessonLog, args) -> int:
        return _each(log, args.ids, lambda i: log.set(i, status=status, note=args.note))  # type: ignore[arg-type]

    return run


def cmd_aim(log: LessonLog, args) -> int:
    return _each(log, args.ids, lambda i: log.set(i, target=args.target, rule=args.rule, axis=args.axis, model=args.model))


def cmd_check(log: LessonLog, args) -> int:
    problems = []
    for x in log.all():
        path = target_file(x.target)
        if x.target and path is not None and not path.is_file():
            problems.append(f"{x.id} ({x.status}): target file missing: {x.target}")
        elif x.status == "promoted" and path is not None and not cited(x):
            problems.append(f"{x.id}: promoted but not cited in {x.target}")
        elif x.status == "promoted" and not x.target:
            problems.append(f"{x.id}: promoted with no target")
    ids = {x.id for x in log.all()}
    for path in sorted(SKILL_DIR.rglob("*.md")) + sorted((SKILL_DIR.parent / "thm-performance").rglob("*.md")):
        if path.name == "skill-improvement-notes.md":
            continue
        for found in sorted(set(re.findall(r"\(L\d{4,}\)", path.read_text(encoding="utf-8", errors="replace")))):
            if found.strip("()") not in ids:
                problems.append(f"{path.relative_to(SKILL_DIR.parent)} cites {found}, which is not in the log")
    for p in problems:
        print(ascii_(p))
    s = log.summary()
    print(ascii_(f"{s['total']} lessons: {s['candidate']} candidate, {s['proven']} proven, {s['promoted']} promoted, {s['retired']} retired; {len(problems)} problem(s)"))
    return 1 if problems else 0


def cmd_seed(log: LessonLog, args) -> int:
    rows = json.loads(Path(args.file).read_text(encoding="utf-8"))
    added = skipped = 0
    for row in rows:
        projects = row.pop("projects", None) or ([row.pop("project")] if row.get("project") else [])
        row.pop("project", None)
        status = row.pop("status", None)  # None: whatever the sightings make it
        note = row.pop("note", "")
        try:
            x = log.add(project=projects[0] if projects else "", by=row.pop("by", "agent"), ts=row.pop("ts", None), **row)
        except LessonRefused as exc:
            if exc.code == "duplicate_lesson":
                skipped += 1
                continue
            print(ascii_(f"REFUSED {exc.code}: {exc.detail}\n  {row.get('rule')}"), file=sys.stderr)
            return 1
        for extra in projects[1:]:
            x = log.sight(x.id, project=extra)
        if (status and status != x.status) or note:
            log.set(x.id, status=status, note=note or None)
        added += 1
    print(f"added {added}, already there {skipped}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="the lesson log's promotion review (a developer tool)")
    ap.add_argument("--log", default=None, help="the lessons.jsonl to use; default: <projects dir>/_agent/lessons.jsonl from config.toml")
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("review", help="lessons waiting, grouped by target, proven and widely seen first")
    p.add_argument("--model")
    p.add_argument("--axis")
    p.add_argument("--proven", action="store_true", help="only the proven ones")
    p = sub.add_parser("show")
    p.add_argument("id")
    p = sub.add_parser("promote", help="mark lessons promoted, once their id is cited in the target file")
    p.add_argument("ids", nargs="+")
    p.add_argument("--target", default=None)
    p.add_argument("--note", default=None)
    p.add_argument("--force", action="store_true", help="skip the citation check (a rule merged with another's wording)")
    for name, helptext in (("prove", "the user confirmed it: candidate to proven"), ("retire", "no longer applies"), ("reopen", "back to candidate")):
        p = sub.add_parser(name, help=helptext)
        p.add_argument("ids", nargs="+")
        p.add_argument("--note", default=None)
    p = sub.add_parser("aim", help="change where a lesson would land, or reword it")
    p.add_argument("ids", nargs="+")
    p.add_argument("--target", default=None)
    p.add_argument("--rule", default=None)
    p.add_argument("--axis", default=None)
    p.add_argument("--model", default=None)
    sub.add_parser("check", help="promoted ids cited in their targets, targets exist, cited ids exist")
    p = sub.add_parser("seed", help="add records from a JSON list")
    p.add_argument("file")
    args = ap.parse_args(argv)
    log = LessonLog(Path(args.log) if args.log else default_log())
    handlers = {
        "review": cmd_review, "show": cmd_show, "promote": cmd_promote, "prove": cmd_status("proven"), "retire": cmd_status("retired"),
        "reopen": cmd_status("candidate"), "aim": cmd_aim, "check": cmd_check, "seed": cmd_seed,
    }
    try:
        return handlers[args.command](log, args)
    except LessonRefused as exc:
        print(ascii_(f"REFUSED {exc.code}: {exc.detail}"), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
