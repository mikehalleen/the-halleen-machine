# Moss (`moss`)

Workflow names this model has gone by: `moss`. The name on disk does not matter: `guide <workflow>` prints `model: moss` for any graph that drives it, and points here.

General prompt and reference craft is in `../doctrine/prompting.md`; this file is only what is true of this model.

## Shape

What the model takes, and the facts about its workflows that decide what a prompt can do.

Text-to-image. The graph has a negative encoder and a LoRA marker, and carries its own format guide (`guide` says OWN GUIDE): the caption opens with the medium and the subject and describes the finished picture, never an edit instruction.

This file has no proven rules yet: the model arrived after the last merge. Work from the guide, and file what you learn (`lesson add --model moss ...`); `lesson list --model moss` shows what is waiting for review.

## Proven

Held on real takes. A rule from a promotion review carries its lesson id.

Nothing proven on a THM take yet.

## Probed

Vendor guidance, or held once: give each one probe take before a batch relies on it.
- The negative does not keep a common prop out: it kept appearing. Remove it afterwards with an edit pass (L0036).

`lesson list --model moss` shows lessons filed since the last review: read those as probed too.

## Failed

What this model does not do, so nobody spends a take learning it again.

Nothing recorded yet.
