"""Derive a portable, non-textual feature index from the pinned public manifests."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'skills/x-meme-reply'
sys.path.insert(0, str(SKILL / 'scripts'))
from templates import features


def build(static, gif):
    spec = json.loads((ROOT / 'data/library-v2-20261215.json').read_bytes())
    result = {}
    for kind, manifest in [('static', static), ('gif', gif)]:
        raw = manifest.read_bytes()
        if hashlib.sha256(raw).hexdigest() != spec['manifest_sha256'][kind]:
            raise ValueError('Use the original public release manifest')
        for row in json.loads(raw)['templates']:
            result[row['sha256']] = dict(scenes=[sorted(group) for group in features(row)])
    output = SKILL / 'assets/features.json'
    output.parent.mkdir(exist_ok=True)
    output.write_text('{\n' + ',\n'.join(json.dumps(key) + ':' + json.dumps(value, separators=(',', ':'))
                                          for key, value in sorted(result.items())) + '\n}\n', encoding='utf-8')
    print('Indexed templates:', len(result))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('static', type=Path)
    parser.add_argument('gif', type=Path)
    arguments = parser.parse_args()
    build(arguments.static, arguments.gif)
