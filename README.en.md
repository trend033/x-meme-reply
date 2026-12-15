# X Meme Reply

![我是来搞笑的 — a serious orange cat holding a rubber chicken](docs/assets/cover-meme.png)

An agent skill that turns one X post into **one complete static or animated GIF meme by default**, with optional two distinct original templates and separately enabled comparative scoring, plus a Chinese/English report. No independent post-generation review is performed; two variants may share a joke. **Creation only. Nothing is posted.**

[All 52 examples](docs/gallery.md) · [中文 README](README.md) · [Installation and usage (Chinese)](docs/getting-started.md) · [Configuration and troubleshooting (Chinese)](docs/configuration.md) · [Skill](skills/x-meme-reply/SKILL.md)

## Install

Modes: `static` (default), `gif`, and stable per-request `mixed` with configurable GIF ratio 0–1. Default: one variant, scoring off. GIF failure never falls back to static. See the [v2 release download guide](docs/getting-started.md).

**[Download the Meme Library (3,156 templates, about 851 MB)](https://github.com/trend033/x-meme-reply/releases/download/meme-library-v1/x-meme-library-3156.zip)**

After extracting, open `index.html` for offline browsing and give the skill the absolute path to the extracted `manifest.json` (image paths resolve relative to its directory).

Requires Git and Python 3.10+ (Pillow 11.3.0 for mechanical helpers). Run from a new parent location:

```sh
git clone https://github.com/trend033/x-meme-reply.git
cd x-meme-reply
python3 scripts/install.py
```

Default destination: `${CODEX_HOME:-$HOME/.codex}/skills/x-meme-reply`. Existing destinations are refused. For another compatible host, use `--skills-dir /path/to/your/skills`, then restart the host. SKILL.md compatibility must be confirmed by the host; `agents/openai.yaml` is optional UI metadata.

## Requirements

Bring a read-only connector/browser that reads complete posts and all source media, image-aware inference, accurate caption rendering, and attachment delivery. Configure creator/layout/background/reporter and optional comparator with official model IDs. The example uses `gpt-5.4` with `low` reasoning effort; each role remains configurable. See the [official model and configuration notes](docs/configuration.md). Calls have a 300-second deadline, at most one identical-input confirmed-ended timeout retry, and at most two concurrent model calls. Each lane has two content and two lookup attempts. There is no reviewer/final-review role.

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

Read the entire post and all media, preserve original templates and fixed text, then mechanically render one static/GIF by default. Two independent lanes and actual comparison are separate options. No final content, visual, or layout review is added. Outputs include actual images, previews, offline embedded report.html, report.md and result.json; scores remain null unless comparison ran. Always publish_performed=false and reply_url=null.
