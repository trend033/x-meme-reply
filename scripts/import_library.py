"""Import only the pinned public template files. No network or archive extraction APIs."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tempfile
from zipfile import ZipFile

from build_library import sha
from meme_runtime import inspect_media


INDEX = Path(__file__).resolve().parents[1] / 'data/library-v2-20261215.json'


def import_library(parts, destination, kind):
    spec = json.loads(INDEX.read_bytes())
    assets = [asset for asset in spec['assets'] if asset['name'].startswith('x-meme-' + kind + '-')]
    if not assets or destination.exists() or destination.is_symlink():
        raise ValueError('Use a new destination for each dataset')
    files = []
    for asset in assets:
        path = parts / asset['name']
        if path.stat().st_size != asset['bytes'] or sha(path) != asset['sha256']:
            raise ValueError('Archive mismatch: ' + asset['name'])
        files.append(path)
    with ZipFile(files[-1]) as archive:
        raw = archive.read('library/manifest.json')
    if hashlib.sha256(raw).hexdigest() != spec['manifest_sha256'][kind]:
        raise ValueError('Unexpected public manifest')
    data = json.loads(raw)
    rows = {row['path']: row for row in data['templates']}
    stats = spec['stats'][kind]
    if (data['media_kind'] != kind or data['version'] != spec['version'] or
            not len(rows) == len(data['templates']) == data['count'] == stats['inventory']):
        raise ValueError('Inconsistent template inventory')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
        root = Path(temporary) / 'library'
        (root / 'media').mkdir(parents=True)
        eligible = 0
        for path in files:
            with ZipFile(path) as archive:
                for member in archive.infolist():
                    if not member.filename.startswith('library/media/'):
                        continue
                    relative = member.filename[len('library/'):]
                    if not re.fullmatch(r'media/[0-9]{4}-[a-f0-9]{16}\.(?:png|jpe?g|gif|webp)', relative):
                        raise ValueError('Invalid template filename')
                    row = rows.pop(relative, None)
                    if row is None or member.file_size != row['bytes']:
                        raise ValueError('Unexpected or duplicate template')
                    payload = archive.read(member)
                    if hashlib.sha256(payload).hexdigest() != row['sha256']:
                        raise ValueError('Template digest mismatch')
                    target = root / relative
                    target.write_bytes(payload)
                    if row['technical_eligible']:
                        if inspect_media(target) != row['technical']:
                            raise ValueError('Decoded template mismatch')
                        eligible += 1
                    row.pop('source_original', None)
        if rows or eligible != stats['eligible']:
            raise ValueError('Incomplete template set')
        data['distribution'] = 'media-only'
        (root / 'manifest.json').write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        if destination.exists() or destination.is_symlink():
            raise FileExistsError('Destination already exists')
        root.rename(destination)
    return dict(kind=kind, inventory=data['count'], eligible=eligible, parts=len(files))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kind', choices=['static', 'gif'])
    parser.add_argument('parts', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    print(json.dumps(import_library(args.parts, args.destination, args.kind)))
