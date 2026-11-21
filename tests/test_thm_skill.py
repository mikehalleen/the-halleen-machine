"""The thm-agent skill's own shape: the files SKILL.md names exist, every model has a recipe
in the four-section form, the doctrine's shot spec and the lesson log's axes agree, and the
lesson ids the skill cites are real. No server, no network: this is the check that a lesson
learned on one project cannot silently fail to reach the files the next session reads."""

import re
import sys
from pathlib import Path

import pytest

from thm_core import workflow_models as wm
from thm_core.lessons import AXES, SHOT_AXES, TARGET_RE, LessonLog, lessons_path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "thm-agent" / "skill"
SKILL = SKILLS / "thm-agent"
PERFORMANCE = SKILLS / "thm-performance"
RECIPES = SKILL / "recipes"
DOCTRINE = SKILL / "doctrine"
ARCHIVE = "skill-improvement-notes.md"
RECIPE_SECTIONS = ["Shape", "Proven", "Probed", "Failed"]
# SKILL.md is the agent's system prompt on every turn. It is the contract (modes, the loop,
# refusals), so it is not small; this stops craft from drifting back into it.
SKILL_MD_BUDGET = 72_000

sys.path.insert(0, str(ROOT / "thm-agent"))
import cli  # noqa: E402


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _skill_files() -> list[Path]:
    return [p for p in sorted(SKILL.rglob("*.md")) if p.name != ARCHIVE] + sorted(PERFORMANCE.glob("SKILL.md"))  # thm-performance does not ship


def _md_refs(text: str) -> set[str]:
    """Backticked paths to a markdown file or a script, leaving out templates (`<model>`)."""
    refs = set(re.findall(r"`((?:\.\./)*[A-Za-z0-9_./\-]+\.(?:md|py))`", text))
    return {r for r in refs if "<" not in r and r != ARCHIVE}  # the archive does not ship


def _resolves(ref: str, from_file: Path) -> bool:
    """A reference resolves from the file's own folder, from the skill root, or (the sibling
    skill, written from the main skill's point of view) from the repo."""
    if ref == "GUIDE.md":  # every tool's own guide, named generically
        return True
    bases = [from_file.parent, SKILL, SKILLS, ROOT / "thm-agent", ROOT]
    return any((base / ref).is_file() for base in bases)


def test_every_file_the_skill_names_exists():
    missing = []
    for path in _skill_files():
        for ref in sorted(_md_refs(_text(path))):
            if not _resolves(ref, path):
                missing.append(f"{path.relative_to(SKILLS)} -> {ref}")
    assert not missing, "the skill points at files that are not there:\n  " + "\n  ".join(missing)


def test_the_old_flat_files_are_gone_and_nothing_names_them():
    for old in ("filmmaking.md", "qc.md", "iteration.md", "recipes.md", "project-recipes.md"):
        assert not (SKILL / old).exists(), f"{old} moved under doctrine/ or recipes/"
    stale = []
    for path in _skill_files():
        for m in re.finditer(r"`(recipes\.md|project-recipes\.md)`", _text(path)):
            stale.append(f"{path.relative_to(SKILLS)}: {m.group(1)}")
    assert not stale, stale


def test_skill_md_layers_and_budget():
    text = _text(SKILL / "SKILL.md")
    for needed in ("doctrine/filmmaking.md", "doctrine/prompting.md", "doctrine/qc.md", "doctrine/iteration.md", "recipes/<model>.md", "## What a take taught you", "lesson add", "lesson again", "workflows model"):
        assert needed in text, f"SKILL.md no longer mentions {needed}"
    assert len(text.encode("utf-8")) <= SKILL_MD_BUDGET, "SKILL.md grew past its budget: craft belongs in doctrine/ or recipes/"
    assert ARCHIVE in text  # named once, as the archive nobody reads
    assert "lesson" in cli.HANDLERS and "lesson" in cli.DOING


@pytest.mark.parametrize("model", [m.id for m in wm.MODELS])
def test_every_model_has_a_recipe_in_the_four_section_form(model):
    path = RECIPES / f"{model}.md"
    assert path.is_file(), f"no recipe for {model}: add recipes/{model}.md (Shape, Proven, Probed, Failed)"
    text = _text(path)
    assert text.startswith(f"# {wm.MODELS_BY_ID[model].label} (`{model}`)"), "the title is the model's label and id"
    assert re.findall(r"^## (.+)$", text, flags=re.M) == RECIPE_SECTIONS, f"{path.name} has the sections {RECIPE_SECTIONS}, in that order"
    for alias in wm.MODELS_BY_ID[model].aliases:
        assert f"`{alias}`" in text, f"{path.name} lists every workflow name the model has gone by; {alias} is missing"


def test_every_recipe_file_is_a_known_model_and_the_index_lists_them_all():
    files = {p.stem for p in RECIPES.glob("*.md")} - {"README"}
    assert files == {m.id for m in wm.MODELS}, "recipes/ and thm_core.workflow_models.MODELS name the same models"
    index = _text(RECIPES / "README.md")
    for m in wm.MODELS:
        assert f"`{m.id}.md`" in index


def test_every_curated_workflow_lands_on_a_recipe():
    missing = []
    for folder in ("workflows_image", "workflows_video", "workflows_refmod"):
        for path in sorted((ROOT / folder).glob("*.json")):
            if path.name.startswith("_"):
                continue
            model = wm.model_for_path(path)
            if model is None or not (RECIPES / f"{model}.md").is_file():
                missing.append(f"{folder}/{path.name} -> {model}")
    assert not missing, f"a workflow with no recipe: {missing}"


def test_skeletons_name_their_models():
    skeletons = sorted((RECIPES / "skeletons").glob("*.md"))
    if not skeletons: pytest.skip("recipes/skeletons/ does not ship")
    for path in skeletons:
        head = _text(path).split("\n", 4)
        assert head[2].startswith("**Models**: "), f"{path.name} opens with its models"
        models = re.findall(r"`([a-z0-9.\-]+)` \(`\.\./", head[2])
        assert models and all(m in wm.MODELS_BY_ID for m in models), f"{path.name}: {models}"


def test_the_shot_spec_and_the_lesson_axes_agree():
    film = _text(DOCTRINE / "filmmaking.md")
    table = film.split("## The shot spec", 1)[1].split("\n\n", 2)[1]
    fields = re.findall(r"^\| \*\*([a-z ]+)\*\* \|", table, flags=re.M)
    assert [f.replace(" ", "_") for f in fields] == list(SHOT_AXES), "the spec's fields are the lesson log's shot axes, in order"
    assert set(SHOT_AXES) < set(AXES)
    qc = _text(DOCTRINE / "qc.md")
    for heading in ("## The spec check", "## Rung gates: what each rung can judge", "## From the verdict to the next move", "## When a take teaches you something"):
        assert heading in qc
    check = qc.split("## The spec check", 1)[1].split("## Method", 1)[0]
    for field in fields:
        assert re.search(rf"^\| {field} \|", check, flags=re.M), f"the spec check has no row for {field}"
    # every axis the skill tells the agent to use is one the server accepts
    skill = _text(SKILL / "SKILL.md")
    listed = re.search(r"or one of ((?:`[a-z_]+`,?\s*)+)", skill)
    assert listed, "SKILL.md lists the non-spec axes"
    assert set(re.findall(r"`([a-z_]+)`", listed.group(1))) == set(AXES) - set(SHOT_AXES)


def test_doctrine_does_not_frame_itself_as_history():
    for path in list(DOCTRINE.glob("*.md")) + [p for p in RECIPES.glob("*.md")]:
        text = _text(path)
        assert not re.search(r"restated (for|in) (2\.x|bin terms)|Hard-won rules from 1\.x", text), f"{path.name} still opens as a 1.x port"


def test_cited_lessons_are_well_formed_and_real():
    cited: dict[str, list[str]] = {}
    for path in _skill_files():
        for lesson_id in re.findall(r"\((L\d+)\)", _text(path)):
            assert re.fullmatch(r"L\d{4,}", lesson_id), f"{path.name}: {lesson_id}"
            cited.setdefault(lesson_id, []).append(str(path.relative_to(SKILLS)).replace("\\", "/"))
    log_path = lessons_path(ROOT / "projects")
    if not log_path.is_file():
        pytest.skip("no lesson log in this checkout")
    lessons = {x.id: x for x in LessonLog(log_path).all()}
    unknown = sorted(set(cited) - set(lessons))
    assert not unknown, f"the skill cites lessons the log does not have: {unknown}"
    for lesson in lessons.values():
        assert not lesson.target or TARGET_RE.match(lesson.target)
        if lesson.status == "promoted" and not lesson.target.startswith("system-prompt:"):
            target = "thm-agent/" + lesson.target.split("#", 1)[0] if not lesson.target.startswith("../") else lesson.target[3:].split("#", 1)[0]
            assert target in cited.get(lesson.id, []), f"{lesson.id} is promoted into {lesson.target} but that file does not cite it"
