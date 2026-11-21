"""Which model a workflow drives, read from its graph rather than its file name.

Workflow files get renamed and re-exported; the model inside them does not change. The agent's
recipes (``thm-agent/skill/thm-agent/recipes/<model>.md``) and its lessons are keyed by the
model id found here, so a rename costs nothing.

Resolution order for one workflow:

1. an override the user or the agent recorded (``workflow_models.json`` beside the kind
   folders), looked up by the graph's signature first and by file name second, so the
   override follows the graph through a rename;
2. the first entry of ``MODELS`` whose marks appear in the graph;
3. an entry whose ``aliases`` name the file;
4. nothing: the workflow has no known model and the agent works from its prompt guide.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

OVERRIDES_FILENAME = "workflow_models.json"
MODEL_ID_RE = re.compile(r"^[a-z0-9][a-z0-9.\-]{0,39}$")

_WEIGHT_RE = re.compile(r"\.(safetensors|gguf|ckpt|pth|sft|pt|bin)$", re.IGNORECASE)
# inputs that name the model an API node calls
_MODEL_INPUT_KEYS = ("model", "model_name", "model_id")
# classes every graph has, which say nothing about the model
_GENERIC_CLASSES = frozenset({
    "LoadImage", "LoadVideo", "SaveImage", "SaveVideo", "PreviewImage", "PreviewAny", "CLIPTextEncode", "CreateVideo",
    "VAEDecode", "VAEEncode", "VAELoader", "CLIPLoader", "KSampler", "EmptyLatentImage", "VHS_LoadVideo", "VHS_VideoCombine",
})


@dataclass(frozen=True)
class ModelDef:
    """One model the agent has craft for. ``classes`` / ``files`` / ``inputs`` are marks: a
    graph matches when any class type is present, or any substring appears in a weight file
    name or a model input (compared in lower case). ``also`` narrows a ``files`` match: every
    one of them must appear too."""

    id: str
    label: str
    kind: str  # image | video
    classes: tuple[str, ...] = ()
    files: tuple[str, ...] = ()
    inputs: tuple[str, ...] = ()
    aliases: tuple[str, ...] = ()  # workflow file stems this model has gone by, newest first


# Order matters: the first match wins, so the narrow marks come before the broad ones.
MODELS: tuple[ModelDef, ...] = (
    ModelDef(
        "minimax-h3", "MiniMax H3", "video",
        classes=("MiniMaxH3ReferenceToVideo", "MiniMaxH3RefModExtract", "MiniMaxH3RefModApply", "MiniMaxH3RefModsLoader"),
        files=("minimax_h3",),
        aliases=("minimax_h3", "minimax_h3_r2v", "minimax_h3_r2v_enhancer", "minimax_h3_r2v_export", "minimax_h3_refmod_build", "THM-video_minimax_h3_r2v"),
    ),
    ModelDef(
        "seedance-2.5", "Seedance 2.5", "video",
        classes=("ByteDance2ReferenceNode",), inputs=("seedance 2.5", "seedance-2-5"),
        aliases=("api_seedance2_5_r2v", "api_seedance2_5_r2v_enhanced"),
    ),
    ModelDef(
        "seedance-1.5", "Seedance 1.5 pro", "video",
        inputs=("seedance-1-5",), classes=("ByteDanceFirstLastFrameNode", "ByteDanceImageToVideoNode"),
        aliases=("api_bytedace_seedance1_5_i2v", "api_bytedace_seedance1_5_flf2v", "THM-api_bytedace_seedance1_5_i2v", "THM-api_bytedace_seedance1_5_flf2v"),
    ),
    ModelDef(
        "kling", "Kling start-end", "video",
        classes=("KlingStartEndFrameNode",),
        aliases=("api_kling_flf", "THM-api_kling_flf", "THM_api_kling_flf"),
    ),
    ModelDef(
        "ltx-2.5", "LTX 2.5", "video",
        files=("ltx-2.5",),
        aliases=("ltx2.5", "THM-video_ltx2_5_flf2v"),
    ),
    ModelDef(
        "wan-2.2", "WAN 2.2", "video",
        files=("wan2.2",), classes=("WanFirstLastFrameToVideo", "WanFunInpaintToVideo"),
        aliases=("wan2.2_14B", "wan2.2_5B", "THM_video_wan2_2_14B_fun_inpaint", "THM_video_wan2_2_5B_ti2v_FLF2V"),
    ),
    ModelDef(
        "klein", "FLUX.2 Klein", "image",
        files=("flux-2-klein",),
        aliases=("klein", "klein_enhanced", "klein_multi_image"),
    ),
    ModelDef(
        "krea-2", "Krea 2 turbo", "image",
        files=("krea2_turbo", "krea2-turbo"),
        aliases=("krea2_turbo", "THM-image_krea2_turbo_t2i_int8"),
    ),
    ModelDef(
        "moss", "Moss", "image",
        files=("moss_image",),
        aliases=("moss",),
    ),
    ModelDef(
        "sdxl", "SDXL", "image",
        files=("sdxl",),
        aliases=("sdxl_analog_madness", "pose_factory"),
    ),
)
MODELS_BY_ID: dict[str, ModelDef] = {m.id: m for m in MODELS}


def _nodes(graph: Any) -> list[dict]:
    if not isinstance(graph, dict):
        return []
    return [n for n in graph.values() if isinstance(n, dict) and "class_type" in n]


def graph_marks(graph: Any) -> tuple[set[str], set[str], set[str]]:
    """``(class types, weight file names, model inputs)`` of an API-format graph, the last two
    in lower case."""
    classes: set[str] = set()
    files: set[str] = set()
    inputs: set[str] = set()
    for node in _nodes(graph):
        classes.add(str(node.get("class_type") or ""))
        for key, value in (node.get("inputs") or {}).items():
            if not isinstance(value, str):
                continue
            if _WEIGHT_RE.search(value):
                files.add(value.replace("\\", "/").rsplit("/", 1)[-1].lower())
            elif key in _MODEL_INPUT_KEYS and value.strip():
                inputs.add(value.strip().lower())
    return classes, files, inputs


def signature(graph: Any) -> str:
    """A short hash of what makes this graph this model: its diffusion weights and API model
    inputs, or (an API graph that names neither) its non-generic class types. Stable through a
    rename, a retitle and a prompt edit."""
    classes, files, inputs = graph_marks(graph)
    weights = sorted(
        str(v).replace("\\", "/").rsplit("/", 1)[-1].lower()
        for n in _nodes(graph)
        for k, v in (n.get("inputs") or {}).items()
        if k in ("unet_name", "ckpt_name") and isinstance(v, str)
    )
    parts = weights + sorted(inputs)
    if not parts:
        parts = sorted(c for c in classes if c and c not in _GENERIC_CLASSES and not c.startswith("Primitive"))
    if not parts:
        return ""
    return hashlib.sha1("|".join(parts).encode("utf-8")).hexdigest()[:12]


def detect_model(graph: Any, name: str = "") -> str | None:
    """The model id for a graph, from its marks, else from the file name's aliases."""
    classes, files, inputs = graph_marks(graph)
    for model in MODELS:
        if any(c in classes for c in model.classes):
            return model.id
        if any(mark in f for mark in model.files for f in files):
            return model.id
        if any(mark in i for mark in model.inputs for i in inputs):
            return model.id
    stem = Path(name).stem.lower() if name else ""
    if stem:
        for model in MODELS:
            if stem in (a.lower() for a in model.aliases):
                return model.id
    return None


def overrides_path(workflows_dir: Path | str) -> Path:
    """Beside the kind folders, like them a sibling of the workflows dir, so a test or a second
    install keeps its own."""
    return Path(workflows_dir).parent / OVERRIDES_FILENAME


def load_overrides(workflows_dir: Path | str) -> dict[str, dict[str, str]]:
    try:
        data = json.loads(overrides_path(workflows_dir).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    return {
        "by_signature": {str(k): str(v) for k, v in (data.get("by_signature") or {}).items()},
        "by_name": {str(k): str(v) for k, v in (data.get("by_name") or {}).items()},
    }


def set_override(workflows_dir: Path | str, graph: Any, name: str, model: str | None) -> None:
    """Record (or with ``model`` None, forget) the model for a workflow, under its signature and
    its name."""
    data = load_overrides(workflows_dir)
    sig = signature(graph)
    stem = Path(name).stem
    for table, key in (("by_signature", sig), ("by_name", stem)):
        if not key:
            continue
        if model:
            data[table][key] = model
        else:
            data[table].pop(key, None)
    path = overrides_path(workflows_dir)
    path.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")


def model_for_graph(graph: Any, name: str, workflows_dir: Path | str | None = None) -> str | None:
    if workflows_dir is not None:
        over = load_overrides(workflows_dir)
        sig = signature(graph)
        hit = (sig and over["by_signature"].get(sig)) or over["by_name"].get(Path(name).stem)
        if hit:
            return hit
    return detect_model(graph, name)


def model_for_path(path: Path | str, workflows_dir: Path | str | None = None) -> str | None:
    """The model id for a workflow file, or None when the file cannot be read or nothing matches."""
    p = Path(path)
    try:
        graph = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return model_for_graph(graph, p.name, workflows_dir)


def model_label(model: str | None) -> str | None:
    if not model:
        return None
    known = MODELS_BY_ID.get(model)
    return known.label if known else model
