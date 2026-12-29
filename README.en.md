# X Meme Reply

![我是来搞笑的 — a serious orange cat holding a rubber chicken](docs/assets/cover-meme.png)

An agent skill that turns one X post into **one complete static or animated GIF meme by default**, with optional two distinct original templates and separately enabled comparative scoring, plus a Chinese/English report. No independent post-generation review is performed; two variants may share a joke. **Creation only. Nothing is posted.**

[All 103 examples](docs/gallery.md) · [中文 README](README.md) · [Installation and usage (Chinese)](docs/getting-started.md) · [Configuration and troubleshooting (Chinese)](docs/configuration.md) · [Skill](skills/x-meme-reply/SKILL.md)

## Install

Modes: `static` (default), `gif`, and stable per-request `mixed` with configurable GIF ratio 0–1. Default: one variant, scoring off. GIF failure never falls back to static. See the [v2 release download guide](docs/getting-started.md).

The [scene index](skills/x-meme-reply/assets/features.json) covers 3,156 static and 2,000 GIF originals. Download the matching [v2 archives](data/library-v2-20261215.json) and use `python3 scripts/import_library.py static downloads static-library` or `python3 scripts/import_library.py gif downloads gif-library`. Give the skill the resulting `manifest.json`. The importer checks all archive and template digests, then decodes eligible media (2,802 static and 1,972 GIF). Media are not covered by the code license.

Requires Git and Python 3.10+ (Pillow 11.3.0 for mechanical helpers). Run from a new parent location:

```sh
git clone https://github.com/trend033/x-meme-reply.git
cd x-meme-reply
python3 scripts/install.py
```

Default destination: `${CODEX_HOME:-$HOME/.codex}/skills/x-meme-reply`. Existing destinations are refused. For another compatible host, use `--skills-dir /path/to/your/skills`, then restart the host. SKILL.md compatibility must be confirmed by the host; `agents/openai.yaml` is optional UI metadata.

## Requirements

Supply a complete post or your own text and media, image-aware inference, a compatible bold font and attachment delivery. See the [configuration notes](docs/configuration.md). Calls have a 900-second deadline with at most one identical-input retry after a confirmed-ended timeout. Each lane has two content and two lookup attempts. There is no reviewer/final-review role.

Use the [configuration example](docs/config.example.json) and [skill contract](skills/x-meme-reply/SKILL.md). No credentials or production runtime are bundled. Incomplete inputs or unavailable capabilities produce explicit incomplete results, never invented scores.

## Invoke

Replace this placeholder with a real single-post URL:

```text
Use $x-meme-reply for https://x.com/<author>/status/<numeric-id>.
Create one complete static meme, scoring off, with English image text
and Chinese/English explanations. Optionally request gif/mixed, two variants,
and separately enable comparison scoring. Deliver files only; do not publish.
```

![Workflow](docs/assets/workflow.svg)

Rotate original template families using local delivery history only. Preserve facts, visible template text, word boundaries and GIF timing. Optional comparison starts with the 360px preview and scores six dimensions once per pair. Only an explicit, image-bound `different_templates: false` verdict can permit one replacement within the original budget. Keep the other image unchanged and compare the new pair. Deliver only the actual PNG/GIF files and a bilingual `report.md`. No feed selection, scheduling or publishing. See the [CLI contract](skills/x-meme-reply/references/execution.md).
