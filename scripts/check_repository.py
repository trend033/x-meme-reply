#!/usr/bin/env python3
"""Offline checks for local links, SVG structure, and non-destructive installation."""

import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]


def file_hashes(directory):
    return {p.relative_to(directory).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in directory.rglob("*") if p.is_file()}


def check_links(directory=ROOT):
    directory = directory.resolve()
    count = 0
    for document in directory.rglob("*.md"):
        text = document.read_text(encoding="utf-8")
        targets = re.findall(r"!?\[[^\]]*\]\(([^)]+)\)", text)
        targets += re.findall(r'<img\s+[^>]*src="([^"]+)"', text)
        for target in targets:
            url = urlsplit(target.strip("<>"))
            if url.scheme or url.netloc or not url.path:
                continue
            path = (document.parent / unquote(url.path)).resolve()
            if not path.is_relative_to(directory) or not path.exists():
                raise ValueError(f"Missing/escaping link in {document.relative_to(directory)}")
            count += 1
    print(f"PASS: {count} local Markdown/image links resolve")


def check_svg():
    assets = list((ROOT / "docs/assets").glob("*.svg"))
    if len(assets) < 3:
        raise ValueError("Expected at least three diagrams")
    for path in assets:
        svg = ET.parse(path).getroot()
        if not svg.tag.endswith("svg") or "viewBox" not in svg.attrib:
            raise ValueError("Invalid SVG root")
        for element in svg.iter():
            tag = element.tag.rsplit("}", 1)[-1]
            if tag in {"script", "foreignObject", "metadata", "image"}:
                raise ValueError(f"Unexpected SVG element: {tag}")
            if any(k.lower().startswith("on") or "href" in k.lower() for k in element.attrib):
                raise ValueError("SVG must not contain event handlers or external references")
    print(f"PASS: {len(assets)} self-contained SVG diagrams (no external images or metadata)")


def check_install():
    source = ROOT / "skills/x-meme-reply"
    with tempfile.TemporaryDirectory(prefix="x-meme-install-") as temporary:
        skills_dir = Path(temporary) / "skills with spaces"
        command = [sys.executable, str(ROOT / "scripts/install.py"), "--skills-dir", str(skills_dir)]
        first = subprocess.run(command, capture_output=True, text=True)
        if first.returncode:
            raise ValueError("Initial isolated installation failed")
        installed = skills_dir / "x-meme-reply"
        if file_hashes(source) != file_hashes(installed):
            raise ValueError("Installed skill differs from source")
        check_links(installed)
        marker = installed / "user-owned.txt"
        marker.write_text("preserve this installation", encoding="utf-8")
        before = file_hashes(installed)
        second = subprocess.run(command, capture_output=True, text=True)
        if second.returncode == 0 or file_hashes(installed) != before:
            raise ValueError("Existing installation was not preserved")
        # Also ensure a dangling symlink cannot be treated as an absent target.
        other = Path(temporary) / "other"
        other.mkdir()
        (other / "x-meme-reply").symlink_to(other / "missing")
        third = subprocess.run(command[:-1] + [str(other)], capture_output=True, text=True)
        if third.returncode == 0 or not (other / "x-meme-reply").is_symlink():
            raise ValueError("Existing symbolic link was not preserved")
    print("PASS: isolated installation matches source; existing files and symlinks are preserved")


def check_fixture():
    fixture = json.loads((ROOT / "examples/offline/result.json").read_text(encoding="utf-8"))
    if not (fixture["illustrative"] and fixture["status"] == "incomplete"
            and fixture["publish_performed"] is False and fixture["reply_url"] is None
            and fixture["recommended_variant"] is None and fixture["model_calls_performed"] is False
            and all(v["humor_score"] is None and v["image"] is None for v in fixture["variants"].values())):
        raise ValueError("Offline fixture claims unperformed results")
    print("PASS: fictional fixture remains incomplete, unscored, and unpublished")


def main():
    try:
        check_links()
        check_svg()
        check_install()
        check_fixture()
    except (OSError, ValueError, ET.ParseError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print("Offline checks only: no X access, model calls, or real meme end-to-end test.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
