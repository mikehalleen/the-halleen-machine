"""How long a render will take, from how long renders like it actually took.

A render's *profile* is what moves its time: the workflow, the cheap settings (quarter size,
draft), and on a reference workflow the mix of references (video references roughly double a
MiniMax render; more images and RefMods add a little). A video's time is kept per second of
output, so a 6 s and a 12 s clip share one number; anything else is per render.

Times are ComfyUI's own execution seconds (``Generation.exec_seconds``): the render alone, never
the wait in its queue.

Two layers:

* **Defaults**, machine-wide, in ``<projects>/_estimates.json``. Built once from the recent
  history already on disk; on a fresh install there is none, and a profile's default is
  established by its first renders (up to ``SEED_N`` of them), then left alone. Every project
  starts from these.
* **The project's own**, read from its generation log: as a project renders, its estimates move
  toward what that project actually takes. Nothing flows back into the defaults (folding a
  project's numbers into them is a later, explicit step).

An estimate walks from the most specific profile to the broadest (the same workflow with any
references, then the model behind it) and takes the first that has anything to say.
"""

from __future__ import annotations

import json
import statistics
import threading
from pathlib import Path
from typing import Any

from thm_core import Env, Generation, Project, ProjectStore
from thm_core.models import GenerationReference, PlannedRender
from thm_core.workflow_models import model_for_path
from thm_core.workflow_names import resolve_curated_workflow

DEFAULTS_FILENAME = "_estimates.json"
SEED_N = 10  # renders that establish a default; after that it is fixed
RECENT_N = 20  # a project's own: the latest renders of a profile count, older ones drift out
PRIOR_WEIGHT = 2  # how many renders' worth the default counts for against a project's first few
TRUST_N = 5  # from this many of its own renders a project's number stands alone


def _draft(params: dict[str, Any]) -> str:
    bits = []
    if params.get("quarter"):
        bits.append("q")
    if params.get("draft"):
        bits.append("d")
    if params.get("steps"):
        bits.append(f"s{params['steps']}")
    return "".join(bits) or "full"


def _length(gen: Generation) -> float:
    try:
        return float(gen.params.get("length_s") or 0)
    except (TypeError, ValueError):
        return 0.0


class Estimator:
    def __init__(self, store: ProjectStore, workflows_dir: Path | str | None):
        self.store = store
        self.workflows_dir = Path(workflows_dir) if workflows_dir else None
        self.path = Path(store.projects_dir) / DEFAULTS_FILENAME
        self._lock = threading.RLock()
        self._defaults: dict[str, list[float]] | None = None
        self._models: dict[str, str | None] = {}
        # slug -> (log stat, key -> recent per-unit seconds, oldest first)
        self._projects: dict[str, tuple[Any, dict[str, list[float]]]] = {}

    # -- profiles ---------------------------------------------------------------

    def _model(self, workflow: str) -> str | None:
        if workflow not in self._models:
            path = resolve_curated_workflow(workflow, self.workflows_dir)
            self._models[workflow] = model_for_path(path, self.workflows_dir) if path is not None else None
        return self._models[workflow]

    def profile(self, project: Project, gen: Generation) -> tuple[list[str], float] | None:
        """The profile keys for a render, most specific first, and the size its time scales by
        (output seconds for a video, else 1). None when there is nothing to key it on."""
        if not gen.workflow:
            return None
        counts = {"image": 0, "video": 0, "refmod": 0}
        for ref in gen.references:
            media = project.media_by_id.get(ref.media)
            kind = media.type if media is not None else "image"
            if kind in counts:
                counts[kind] += 1
        v, i, r = min(counts["video"], 2), min(counts["image"], 4), min(counts["refmod"], 2)
        length = _length(gen)
        per_s = gen.kind == "video" and length > 0
        unit = "s" if per_s else "x"  # never mix a per-second number with a per-render one
        wf = Path(gen.workflow).stem
        head = f"{gen.kind}|{_draft(gen.params)}|{unit}"
        keys = [f"wf:{wf}|{head}|v{v}i{i}r{r}", f"wf:{wf}|{head}|v{v}r{r}", f"wf:{wf}|{head}"]
        model = self._model(gen.workflow)
        if model:
            keys += [f"model:{model}|{head}|v{v}", f"model:{model}|{head}"]
        return keys, (length if per_s else 1.0)

    def _sample(self, project: Project, gen: Generation) -> tuple[list[str], float] | None:
        """The profile keys and the per-unit seconds of a landed render, or None."""
        if gen.status != "done" or not gen.exec_seconds or gen.exec_seconds <= 0:
            return None
        prof = self.profile(project, gen)
        if prof is None:
            return None
        keys, size = prof
        return keys, float(gen.exec_seconds) / (size or 1.0)

    # -- defaults ---------------------------------------------------------------

    def defaults(self) -> dict[str, list[float]]:
        with self._lock:
            if self._defaults is None:
                self._defaults = self._read() if self.path.is_file() else self._bootstrap()
            return self._defaults

    def _read(self) -> dict[str, list[float]]:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            return {str(k): [float(x) for x in v.get("samples", [])] for k, v in (data.get("profiles") or {}).items()}
        except (OSError, ValueError, AttributeError, TypeError):
            return {}

    def _write(self) -> None:
        data = {
            "about": "THM render-time defaults: ComfyUI execution seconds per render (per output second for video), by profile. A project refines its own from its log.",
            "profiles": {k: {"seconds": round(statistics.median(v), 2), "samples": [round(x, 2) for x in v]} for k, v in sorted((self._defaults or {}).items()) if v},
        }
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, indent=1), encoding="utf-8")
        tmp.replace(self.path)

    def _bootstrap(self) -> dict[str, list[float]]:
        """The first defaults, from the renders already on disk: each profile's latest few. A
        new install has none, and gets each profile's as its first renders land."""
        seen: dict[str, list[tuple[str, float]]] = {}
        for slug in self.store.list_projects():
            try:
                project = self.store.load(slug)
                gens = self.store.read_generations(project)
            except Exception:
                continue
            for gen in gens:
                sample = self._sample(project, gen)
                if sample is None:
                    continue
                keys, value = sample
                for key in keys:
                    seen.setdefault(key, []).append((gen.ts, value))
        self._defaults = {k: [v for _, v in sorted(rows)[-SEED_N:]] for k, rows in seen.items()}
        if self._defaults:
            try:
                self._write()
            except OSError:
                pass
        return self._defaults

    # -- the project's own --------------------------------------------------------

    def _own(self, project: Project) -> dict[str, list[float]]:
        stat = self.store._log_stat(self.store._log_path(project, "generations.jsonl"))
        hit = self._projects.get(project.slug)
        if hit is not None and hit[0] == stat:
            return hit[1]
        own: dict[str, list[float]] = {}
        for gen in self.store.read_generations(project):
            sample = self._sample(project, gen)
            if sample is None:
                continue
            keys, value = sample
            for key in keys:
                own.setdefault(key, []).append(value)
        own = {k: v[-RECENT_N:] for k, v in own.items()}
        self._projects[project.slug] = (stat, own)
        return own

    # -- the two calls ------------------------------------------------------------

    def estimate(self, project: Project, gen: Generation) -> float | None:
        """Seconds ComfyUI will spend on this render, or None when no render like it has landed
        anywhere yet."""
        prof = self.profile(project, gen)
        if prof is None:
            return None
        keys, size = prof
        with self._lock:
            defaults = self.defaults()
            own = self._own(project)
            for key in keys:
                mine = own.get(key) or []
                base = defaults.get(key) or []
                if not mine and not base:
                    continue
                if not mine:
                    per = statistics.median(base)
                elif not base or len(mine) >= TRUST_N:
                    per = statistics.median(mine)
                else:
                    per = (statistics.median(mine) * len(mine) + statistics.median(base) * PRIOR_WEIGHT) / (len(mine) + PRIOR_WEIGHT)
                return per * size
        return None

    def planned(self, project: Project, item: PlannedRender, env: Env) -> float | None:
        """The estimate for a render the agent means to send: the bin as it stands now (its
        workflow, length and references) with the settings it will go with."""
        bin_ = project.bins_by_id.get(item.bin)
        if bin_ is None or not bin_.workflow:
            return None
        try:
            kind = env.kind(bin_.workflow)
        except Exception:
            return None
        params = {**({"length_s": bin_.length_s} if kind == "video" and bin_.length_s else {}), **item.params}
        refs = [GenerationReference(ref=r.id, media=r.media, handle=r.handle) for r in bin_.references if r.media]
        gen = Generation(id="plan", bin=bin_.id, kind=kind, ts="", workflow=bin_.workflow, params=params, references=refs)
        return self.estimate(project, gen)

    def landed(self, project: Project, gen: Generation) -> None:
        """A render landed: a profile with no default yet, or one still being established, takes
        its time. The project's own numbers come from its log on the next estimate."""
        sample = self._sample(project, gen)
        if sample is None:
            return
        keys, value = sample
        with self._lock:
            defaults = self.defaults()
            changed = False
            for key in keys:
                have = defaults.setdefault(key, [])
                if len(have) < SEED_N:
                    have.append(value)
                    changed = True
            if changed:
                try:
                    self._write()
                except OSError:
                    pass
