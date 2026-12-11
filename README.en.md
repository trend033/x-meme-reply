# X Meme Reply

![我是来搞笑的 — a serious orange cat holding a rubber chicken](docs/assets/cover-meme.png)

An agent skill that turns one X post into **two complete memes with different templates and different jokes**, with image-based review, genuine comparative scoring, and a Chinese/English report. **Creation only. Nothing is posted.**

[All 31 examples](docs/gallery.md) · [中文 README](README.md) · [Installation and usage (Chinese)](docs/getting-started.md) · [Configuration and troubleshooting (Chinese)](docs/configuration.md) · [Skill](skills/x-meme-reply/SKILL.md)

## Install

Currently, only image memes are supported. GIF mode will be added if more people use the skill.

**[Download the Meme Library (3,156 templates, about 851 MB)](https://github.com/trend033/x-meme-reply/releases/download/meme-library-v1/x-meme-library-3156.zip)**

After extracting, open `index.html` for offline browsing and give the skill the absolute path to the extracted `manifest.json` (image paths resolve relative to its directory).

Requires Git and Python 3.9+. Run from a new parent location:

```sh
git clone https://github.com/trend033/x-meme-reply.git
cd x-meme-reply
python3 scripts/install.py
```

Default destination: `${CODEX_HOME:-$HOME/.codex}/skills/x-meme-reply`. Existing destinations are refused. For another compatible host, use `--skills-dir /path/to/your/skills`, then restart the host. SKILL.md compatibility must be confirmed by the host; `agents/openai.yaml` is optional UI metadata.

## Requirements

This is an instruction package, not a standalone bot. Bring a read-only connector/browser that can read the entire post and relevant media, an image tool that preserves original templates and adds accurate text, and vision-capable inference with isolated contexts and cancellable 120-second calls. Map creator/reviewer/comparator/reporter roles to models actually available to your account. Planning needs medium reasoning, review/comparison high or a documented equivalent. Internal aliases from the original environment are not public services. A local template library is optional and read-only.

Use the role-map [example](docs/config.example.json) as documentation for your host adapter; it is not automatically loaded and contains no authentication. If required models, complete source media, image inputs, or isolation are unavailable, stop and report incomplete. Never invent a score or silently lower the review standard.

## Invoke

Replace this placeholder with a real single-post URL:

```text
Use $x-meme-reply for https://x.com/<author>/status/<numeric-id>.
Create two complete memes using different templates and different jokes.
Use English inside the images. Review full-size and 360px versions,
give genuine comparison scores and Chinese/English explanations. Do not publish.
```

![Workflow](docs/assets/workflow.svg)

Read the entire post, create A/B independently with no cross-fed drafts, preserve template identity and fixed text, review both actual image sizes, then compare the visible jokes. One targeted repair is allowed; timeout retries are bounded. Outputs include PNGs, mobile previews, offline embedded `report.html`, relative-image `report.md`, and evidence-linked `result.json`. Always `publish_performed=false` and `reply_url=null`.
