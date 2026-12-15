#!/usr/bin/env python3
"""Verify an extracted portable library without changing it."""
import argparse
import json
from pathlib import Path
from build_library import sha, safe
from meme_runtime import inspect_media


def check(manifest):
    root = manifest.resolve().parent
    data = json.loads(manifest.read_text())
    safe(data)
    if data['count'] != len(data['templates']):
        raise ValueError('Count mismatch')
    eligible = 0
    for row in data['templates']:
        for part in (row, row.get('source_original')):
            if part is None:
                continue
            relative = Path(part['path'])
            path = (root/relative).resolve(strict=True)
            if relative.is_absolute() or '..' in relative.parts or not path.is_relative_to(root):
                raise ValueError('Unsafe path')
            if sha(path) != part['sha256']:
                raise ValueError('Hash mismatch')
        if row['technical_eligible']:
            meta = inspect_media(root/row['path'])
            if row['technical'] != meta:
                raise ValueError('Technical metadata mismatch')
            eligible += 1
    print(json.dumps(dict(count=data['count'], technical_eligible=eligible, hashes_and_paths_verified=True)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    check(parser.parse_args().manifest)
