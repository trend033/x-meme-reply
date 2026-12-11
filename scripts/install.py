#!/usr/bin/env python3
"""Install only the portable skill. Existing destinations are never overwritten."""

import argparse
import os
from pathlib import Path
import shutil
import sys


def install(skills_dir):
    source = Path(__file__).resolve().parents[1] / "skills" / "x-meme-reply"
    if not (source / "SKILL.md").is_file():
        raise ValueError("Skill source is missing")
    if any(p.is_symlink() for p in source.rglob("*")):
        raise ValueError("Skill source contains a symbolic link; refusing installation")
    destination = skills_dir.expanduser().absolute() / source.name
    if os.path.lexists(destination):
        raise FileExistsError("Destination already exists; review and back up the old installation first")
    destination.parent.mkdir(parents=True, exist_ok=True)
    # copytree also refuses an existing destination, including a concurrent install.
    # An interrupted copy can leave a partial directory; it will not be overwritten.
    shutil.copytree(source, destination)
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    configured_home = os.environ.get("CODEX_HOME")
    default_home = Path(configured_home) if configured_home else Path.home() / ".codex"
    parser.add_argument("--skills-dir", type=Path, default=default_home / "skills",
                        help="Host's configured skill root (not the skill destination itself)")
    args = parser.parse_args()
    try:
        destination = install(args.skills_dir)
    except (OSError, ValueError) as error:
        print(f"Installation stopped: {error}", file=sys.stderr)
        return 1
    print(f"Installed x-meme-reply to {destination}")
    print("Restart your host session, then confirm tool and model capabilities before use.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
