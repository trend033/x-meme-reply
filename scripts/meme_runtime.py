"""Portable mechanical helpers; no network, publishing, or production imports."""
import hashlib
import json
import math
from pathlib import Path
import re
import threading
import time

LIMITS = dict(bytes=15*1024*1024, width=1280, height=1280,
              frames=350, pixels=300_000_000, duration_ms=140000)
MODEL_SLOTS = threading.BoundedSemaphore(2)


def config(value=None):
    result = dict(media_mode='static', gif_ratio=0.5, variant_count=1, scoring=False)
    result.update(value or {})
    if result['media_mode'] not in ('static', 'gif', 'mixed'):
        raise ValueError('media_mode must be static/gif/mixed')
    if isinstance(result['gif_ratio'], bool) or not isinstance(result['gif_ratio'], (int, float)) or not 0 <= result['gif_ratio'] <= 1:
        raise ValueError('gif_ratio must be between 0 and 1')
    if type(result['variant_count']) is not int or result['variant_count'] not in (1, 2):
        raise ValueError('variant_count must be 1 or 2')
    if type(result['scoring']) is not bool or result['scoring'] and result['variant_count'] != 2:
        raise ValueError('Scoring requires two actual variants')
    return result


def choose_media(request_id, settings):
    cfg = config(settings)
    if not request_id:
        raise ValueError('Persist a unique request ID before choosing media')
    draw = int.from_bytes(hashlib.sha256(request_id.encode()).digest()[:8], 'big') / 2**64
    return ('gif' if draw < cfg['gif_ratio'] else 'static') if cfg['media_mode'] == 'mixed' else cfg['media_mode']


def identities(row):
    keys = ('id', 'canonical_template_id', 'variant_of', 'duplicate_of_id', 'sha256',
            'decoded_pixel_sha256', 'normalized_pixel_sha256', 'source_media_sha256',
            'normalized_sequence_sha256')
    return {str(row[k]) for k in keys if row.get(k)} | set(row.get('aliases', []))


def available(row, history):
    return not any(identities(row) & identities(old) for old in history[-50:])


def units(text):
    return len(re.findall(r'[A-Za-z0-9]+(?:[\x27’_-][A-Za-z0-9]+)*|[^\W\d_]', text, re.UNICODE))


def validate_text(fixed, labels):
    if units(fixed + ' ' + ' '.join(labels)) > 40:
        raise ValueError('Fixed plus added visible text exceeds 40 units')
    for text in labels:
        if re.search(r'[。.][\s\x27\x22”’）)]*$', text):
            raise ValueError('Added sentence must not end in a period')


def inspect_media(path, enforce_limits=True):
    from PIL import Image
    path = Path(path)
    size = path.stat().st_size
    with Image.open(path) as image:
        fmt, width, height, frames = image.format, image.width, image.height, image.n_frames if hasattr(image, 'n_frames') else 1
        if fmt not in ('GIF', 'PNG', 'JPEG', 'WEBP'):
            raise ValueError('Unsupported real format')
        if fmt == 'GIF' and frames < 2:
            raise ValueError('Single-frame poster is not an animated GIF')
        if fmt != 'GIF' and frames != 1:
            raise ValueError('Use true GIF for animated output')
        durations, loop = [], image.info.get('loop')
        if enforce_limits and (size > LIMITS['bytes'] or width > LIMITS['width'] or height > LIMITS['height'] or frames > LIMITS['frames'] or width*height*frames > LIMITS['pixels']):
            raise ValueError('Local resource limit exceeded')
        for index in range(frames):
            image.seek(index)
            image.load()
            if fmt == 'GIF':
                durations.append(image.info.get('duration', 0))
        if fmt == 'GIF' and enforce_limits and (any(d <= 0 for d in durations) or sum(durations) > LIMITS['duration_ms']):
            raise ValueError('Invalid/over-limit animation duration')
    return dict(format=fmt, width=width, height=height, frame_count=frames,
                durations_ms=durations, duration_ms=sum(durations), loop=loop, bytes=size,
                sha256=hashlib.sha256(path.read_bytes()).hexdigest(), audio=False,
                visual_review_performed=False, reviewed_indices=[])


def first_frame(source, target):
    from PIL import Image
    with Image.open(source) as image:
        image.seek(0)
        image.convert('RGBA').save(target, format='PNG')
    return dict(role='planning_input_and_mechanical_preview_only', visual_review_performed=False)


def render(source, overlay, target):
    """Overlay is computed once by caller: full-size transparent RGBA white/black captions.

    Write full GIF frames individually so equal frames cannot be coalesced.
    Pillow private writer API is pinned and behavior-tested with Pillow 11.3.
    """
    from PIL import Image, GifImagePlugin
    meta = inspect_media(source)
    with Image.open(overlay) as layer:
        layer = layer.convert('RGBA')
        if layer.size != (meta['width'], meta['height']):
            raise ValueError('Overlay must match source geometry')
        with Image.open(source) as image:
            if meta['format'] != 'GIF':
                Image.alpha_composite(image.convert('RGBA'), layer).convert('RGB').save(target, format='PNG')
            else:
                with open(target, 'wb') as stream:
                    for index, duration in enumerate(meta['durations_ms']):
                        image.seek(index)
                        frame = Image.alpha_composite(image.convert('RGBA'), layer)
                        palette = GifImagePlugin._normalize_mode(frame)
                        params = dict(duration=duration, disposal=2, optimize=False)
                        if meta['loop'] is not None:
                            params['loop'] = meta['loop']
                        palette = GifImagePlugin._normalize_palette(palette, None, params)
                        if index == 0:
                            for block in GifImagePlugin._get_global_header(palette, params):
                                stream.write(block)
                        else:
                            params['include_color_table'] = True
                        GifImagePlugin._write_frame_data(stream, palette, (0, 0), params)
                    stream.write(b';')
    result = inspect_media(target)
    if meta['format'] == 'GIF' and any(meta[k] != result[k] for k in ('frame_count', 'durations_ms', 'loop')):
        raise ValueError('Animation timing/loop changed')
    return result


class Budget:
    def __init__(self):
        self.counts = dict(content=0, lookup=0)

    def take(self, kind):
        if kind not in self.counts or self.counts[kind] >= 2:
            raise ValueError('Budget exhausted')
        self.counts[kind] += 1


def infer(adapter, payload):
    """Adapter must enforce cancellation and 300s deadline before raising TimeoutError.

    Only confirmed-ended timeouts retry, with the very same payload object.
    Credentials and model execution belong to the user's host, never this helper.
    """
    with MODEL_SLOTS:
        for attempt in range(2):
            try:
                return adapter(payload, timeout_seconds=300, tools_enabled=False)
            except TimeoutError as error:
                if attempt or not getattr(error, 'confirmed_ended', False):
                    raise


def complete(request_id, settings, context, make_variant, compare=None):
    """Inject real host callbacks; never synthesize images or model scores."""
    cfg = config(settings)
    mode = choose_media(request_id, cfg)
    result = dict(status='incomplete', actual_media_mode=mode, variant_count=cfg['variant_count'],
                  scoring_enabled=cfg['scoring'], variants=[], comparison=None,
                  recommended_variant=None, publish_performed=False, reply_url=None,
                  post_generation_visual_review_performed=False,
                  post_generation_layout_review_performed=False, stages=[])
    start = time.monotonic()
    production_end = None
    comparison_start = None
    comparison_end = None
    try:
        for index in range(cfg['variant_count']):
            # Each lane receives the complete original input, never another lane's joke.
            variant = make_variant(index, context, mode, Budget(), [v['template'] for v in result['variants']])
            actual = inspect_media(variant['image'])
            if (actual['format'] == 'GIF') != (mode == 'gif'):
                raise ValueError('Chosen media failed; static fallback is forbidden')
            if any(identities(variant['template']) & identities(v['template']) for v in result['variants']):
                raise ValueError('Variants require different original templates')
            variant.update(humor_score=None, media=actual)
            result['variants'].append(variant)
        if cfg['scoring']:
            production_end = time.monotonic()
            comparison_start = production_end
            if compare is None:
                raise ValueError('Actual comparison adapter is required')
            verdict = compare(context, result['variants'])
            if verdict.get('status') != 'completed' or not verdict.get('model') or not verdict.get('reason'):
                raise ValueError('Comparison failed or lacks real model evidence')
            scores = verdict['scores']
            if len(scores) != 2 or any(type(s) not in (int, float) or not math.isfinite(s) or not 0 <= s <= 10 for s in scores):
                raise ValueError('Two actual scores are required')
            winner = verdict['winner']
            if winner not in (0, 1) or scores[winner] < scores[1-winner] or scores[0] == scores[1] and not verdict.get('tie_break_reason'):
                raise ValueError('Invalid winner/tie break')
            for variant, score in zip(result['variants'], scores):
                variant['humor_score'] = score
            result.update(comparison=verdict, recommended_variant=winner)
            comparison_end = time.monotonic()
        result['status'] = 'ready_for_delivery'
    except Exception as error:
        result['failure'] = dict(type=type(error).__name__, message=str(error))
    end = time.monotonic()
    result['stages'].append(dict(name='production', minutes=((production_end or end)-start)/60))
    result['stages'].append(dict(name='optional_comparison',
                                status='executed' if comparison_start else 'not_executed',
                                minutes=((comparison_end or end)-comparison_start)/60 if comparison_start else None))
    result['stages'].append(dict(name='post_generation_review', status='not_executed', minutes=None))
    result['production_total_minutes'] = (end-start)/60
    return result


def timing(intervals):
    """Union actual active intervals; excludes gaps, avoids parallel double counting.

    Each input is (stage, start_seconds, end_seconds). Missing/unexecuted stages
    belong in the report as null, not synthetic intervals.
    """
    def union(values):
        merged = []
        for begin, end in sorted(values):
            if not math.isfinite(begin) or not math.isfinite(end) or end < begin:
                raise ValueError('Invalid timing interval')
            if merged and begin <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], end)
            else:
                merged.append([begin, end])
        return sum(end-begin for begin, end in merged)/60
    stages = {}
    for stage, begin, end in intervals:
        stages.setdefault(stage, []).append((begin, end))
    return dict(stages_minutes={key: union(value) for key, value in stages.items()},
                total_minutes=union([(begin, end) for _, begin, end in intervals]))
