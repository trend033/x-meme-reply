#!/usr/bin/env python3
"""Build sanitized, byte-preserving portable library ZIP parts from a manifest.

Usage: build_library.py MANIFEST OUTPUT --kind static|gif [--part-bytes 1500000000]
Requires Pillow 11.3.0. Source trees are read-only; output must be separate.
"""
import argparse
import collections
import hashlib
import html
import json
from pathlib import Path
import re
import zipfile
from meme_runtime import inspect_media, LIMITS

FIELDS = '''id canonical_template_id name name_zh source_kind source_url page_url source_page
image_url sha256 width height bytes language_preference content_summary_zh suitable_scenarios
unsuitable_scenarios content_notes tags fixed_text_status observed_fixed_visible_text
fixed_visible_text reversal_mechanism roles_emotions text_regions meaning relationship
variant_of variant_policy duplicate_of_id decoded_pixel_sha256 normalized_pixel_sha256
normalized_sequence_sha256 source_media_sha256 visual_fingerprint perceptual_hashes
rights source_content_type source_bytes'''.split()


def sha(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def safe(value):
    if isinstance(value, dict):
        return {k: safe(v) for k, v in value.items() if not any(s in k.lower() for s in ('path', 'audit', 'evidence', 'session', 'proof', 'command', 'rollout'))}
    if isinstance(value, list):
        return [safe(v) for v in value]
    if isinstance(value, str) and re.search(r'/Users/|/private/|/tmp/|orca_session|cli_sol_|task_[a-f0-9]', value):
        raise ValueError('Private metadata in selected public field')
    return value


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n')


def build(manifest, output, kind, part_bytes):
    manifest = manifest.resolve()
    source = json.loads(manifest.read_text())
    output.mkdir(parents=True, exist_ok=False)
    root = output/'library'
    root.mkdir()
    rows, files, failures, counters = [], [], [], collections.Counter()
    for index, raw in enumerate(source['templates']):
        media = (manifest.parent/raw['path']).resolve(strict=True)
        # Input paths may be ../gifs; only generated public paths are containment-enforced.
        digest = sha(media)
        if digest != raw['sha256']:
            raise ValueError('Source media hash mismatch: '+str(index))
        row = safe({k: raw[k] for k in FIELDS if k in raw})
        relative = 'media/'+str(index+1).zfill(4)+'-'+digest[:16]+media.suffix.lower()
        row['path'] = relative
        row['bytes'] = media.stat().st_size
        row['publication_authorized'] = False
        row.setdefault('rights', dict(status='unknown-third-party', notes='Public source is not a copyright license; verify individual rights.'))
        try:
            meta = inspect_media(media, enforce_limits=False)
            if kind == 'gif' and meta['format'] != 'GIF' or kind == 'static' and meta['frame_count'] != 1:
                raise ValueError('Wrong media kind')
            for key in ('width', 'height'):
                if raw[key] != meta[key]:
                    raise ValueError('Manifest dimension mismatch')
            if kind == 'gif' and (raw['frame_count'] != meta['frame_count'] or raw['duration_ms'] != meta['duration_ms']):
                raise ValueError('Manifest animation mismatch')
            eligible = (meta['bytes'] <= LIMITS['bytes'] and meta['width'] <= LIMITS['width'] and meta['height'] <= LIMITS['height'] and meta['frame_count'] <= LIMITS['frames'] and meta['width']*meta['height']*meta['frame_count'] <= LIMITS['pixels'] and meta['duration_ms'] <= LIMITS['duration_ms'] and all(d > 0 for d in meta['durations_ms']))
            row['technical'] = meta
            row['technical_eligible'] = eligible
            row['technical_exclusion_reason'] = None if eligible else ('non-positive-frame-duration' if any(d <= 0 for d in meta['durations_ms']) else 'local-resource-limit')
        except Exception as error:
            row.update(technical_eligible=False, technical_exclusion_reason=str(error))
            failures.append(dict(id=row['id'], reason=str(error)))
        counters['inventory'] += 1
        counters['bytes'] += row['bytes']
        if row['technical_eligible']:
            counters['eligible'] += 1
            counters['eligible_'+row['language_preference']] += 1
        files.append((media, relative))
        original = raw.get('original_download_path')
        if kind == 'gif':
            original = Path(original).resolve(strict=True)
            original_sha = sha(original)
            if original_sha != raw['source_media_sha256']:
                raise ValueError('Original source hash mismatch')
            original_relative = 'originals/'+str(index+1).zfill(4)+'-'+original_sha[:16]+original.suffix.lower()
            row['source_original'] = dict(path=original_relative, sha256=original_sha, bytes=original.stat().st_size)
            files.append((original, original_relative))
            counters['original_bytes'] += original.stat().st_size
        rows.append(row)
        if (index+1) % 100 == 0:
            print(kind, index+1, dict(counters), flush=True)
    public = dict(version='meme-library-v2-20261215', media_kind=kind, count=len(rows),
                  source_manifest_sha256=sha(manifest), local_resource_limits=LIMITS,
                  rights_notice='Third-party works: source availability does not grant publication or redistribution rights; assess applicable law and individual licenses.',
                  templates=rows)
    write_json(root/'manifest.json', public)
    # Relative image links, escaped text, no scripts/network dependencies; 100 entries per page.
    links = []
    for start in range(0, len(rows), 100):
        name = 'index-'+str(start//100+1).zfill(3)+'.html'
        links.append('<a href="'+name+'">'+str(start+1)+'–'+str(min(start+100, len(rows)))+'</a>')
        cards = []
        for row in rows[start:start+100]:
            cards.append('<article><h2>'+html.escape(row['name'])+'</h2><img loading="lazy" width="280" src="'+row['path']+'"><p>'+html.escape(row.get('content_summary_zh',''))+'</p><p>Technical eligible: '+str(row['technical_eligible'])+'</p></article>')
        (root/name).write_text('<!doctype html><meta charset="utf-8"><title>Meme library</title><a href="index.html">Index</a>'+''.join(cards))
    (root/'index.html').write_text('<!doctype html><meta charset="utf-8"><title>Meme library index</title><h1>'+kind+' '+str(len(rows))+'</h1><p>Third-party rights require individual assessment. Technical eligibility is not publication approval.</p>'+' | '.join(links))
    files.extend((p, p.name) for p in root.iterdir() if p.is_file())
    parts, current, written, z = [], None, 0, None
    try:
        for path, relative in files:
            size = path.stat().st_size
            if z is None or written+size > part_bytes:
                if z:
                    z.close()
                current = output/(f'x-meme-{kind}-v2-20261215-part{len(parts)+1:02}.zip')
                parts.append(current)
                z = zipfile.ZipFile(current, 'w', compression=zipfile.ZIP_STORED, allowZip64=True)
                written = 0
            z.write(path, 'library/'+relative)
            written += size
    finally:
        if z:
            z.close()
    member_hashes = {}
    for part in parts:
        with zipfile.ZipFile(part) as archive:
            if archive.testzip() is not None:
                raise ValueError('ZIP CRC failed')
            for info in archive.infolist():
                if info.filename.startswith('/') or '..' in Path(info.filename).parts or info.filename in member_hashes:
                    raise ValueError('Unsafe or duplicate ZIP path')
                with archive.open(info) as stream:
                    digest = hashlib.sha256()
                    for chunk in iter(lambda: stream.read(1024*1024), b''):
                        digest.update(chunk)
                member_hashes[info.filename] = digest.hexdigest()
    for row in rows:
        if member_hashes['library/'+row['path']] != row['sha256']:
            raise ValueError('Packaged hash mismatch')
        if row.get('source_original') and member_hashes['library/'+row['source_original']['path']] != row['source_original']['sha256']:
            raise ValueError('Packaged source-original mismatch')
    assets = [dict(name=p.name, bytes=p.stat().st_size, sha256=sha(p)) for p in parts]
    write_json(output/'acceptance.json', dict(kind=kind, stats=dict(counters), failures=failures, assets=assets,
                                             crc_verified=True, all_references_verified=True, source_and_packaged_sha_match=True))
    (output/'SHA256SUMS.txt').write_text(''.join(a['sha256']+'  '+a['name']+'\n' for a in assets))
    print(json.dumps(dict(stats=dict(counters), assets=assets, failures=failures), ensure_ascii=False), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--kind', choices=('static','gif'), required=True)
    parser.add_argument('--part-bytes', type=int, default=1_500_000_000)
    args = parser.parse_args()
    build(args.manifest, args.output, args.kind, args.part_bytes)
