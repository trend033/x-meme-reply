"""Portable mechanical helpers; no network, publishing, or production imports."""
import hashlib
from io import BytesIO
import math
from pathlib import Path
import re
import threading
import time
import unicodedata

if __package__:
    from .templates import identities
else:
    from templates import identities

LIMITS = dict(bytes=15*1024*1024, width=1280, height=1280,
              frames=350, pixels=300_000_000, duration_ms=140000)
MODEL_SLOTS = threading.BoundedSemaphore(2)
RUBRIC = dict(clarity=20, twist=25, visual=20, voice=15, share=10, specific=10)
FUNCTION_WORDS = set(('am an and are as at be been but by can did do does for from had has have he her him '
                      'his if in is it its me my no not of on or our she so that the their them they this '
                      'to us was we were what when who will with would you your').split())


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


def available(row, history):
    now = time.time()
    return not any(identities(row) & identities(old) for distance, old in enumerate(reversed(history))
                   if distance < 300 or now - old.get('at', 0) < 7 * 86400)


def units(text):
    return len(re.findall(r'[A-Za-z0-9]+(?:[\x27’_-][A-Za-z0-9]+)*|[^\W_]', text, re.UNICODE))


class CreationError(ValueError):
    """Only controlled codes and locators may cross the private workspace boundary."""
    def __init__(self, code, **details):
        super().__init__(code)
        self.details = dict(code=code, **details)


def failure(error, stage, lane=None):
    result = dict(type=type(error).__name__, stage=stage)
    if lane:
        result['lane'] = lane
    if isinstance(error, CreationError):
        result.update(error.details)
    return result


def chinese(text, *, short=False, source=''):
    han = 0
    for char in text:
        name = unicodedata.name(char, '')
        if name.startswith(('CJK UNIFIED IDEOGRAPH', 'CJK COMPATIBILITY IDEOGRAPH')):
            han += 1
        elif not char.isascii() and unicodedata.category(char)[0] in 'LMNC' and not '０' <= char <= '９':
            return False
    if short and len(text) == han == 1:
        return True
    if short and re.fullmatch(r'(?:[0-9]{1,8}|[A-Z]{2,6}[0-9]{0,2})', text):
        if text.lower() in FUNCTION_WORDS:
            return False
        prose = re.sub(r'(?i)(?:https?://|www\.)\S+|[a-z0-9.+_-]+@[a-z0-9.-]+|[@＠#＃][a-z0-9_]+', ' ', source)
        return bool(re.search(r'(?<![A-Za-z0-9_@#$.,+\-])' + re.escape(text)
                              + r'(?![A-Za-z0-9_]|[.,][0-9])', prose))
    words = re.findall('[A-Za-z]+', text.lower())
    return han >= 2 and han >= len(words) and sum(word in FUNCTION_WORDS for word in words) < 2


def validate_text(fixed, labels, *, language=None, source=''):
    if not labels:
        raise CreationError('missing_labels', field='labels')
    for index, text in enumerate(labels):
        locator = dict(field='labels', index=index, correction='rewrite_label_only')
        if not isinstance(text, str) or not text.strip() or text != text.strip() or any(
                unicodedata.category(char) in ('Cc', 'Cf', 'Zl', 'Zp') for char in text):
            raise CreationError('invalid_label', **locator)
        if re.search(r'[@#＃＠]|://|www\.|[\u2600-\u27bf\U0001f000-\U0001faff]', text, re.I):
            raise CreationError('unusable_caption', **locator)
        if re.search(r'[。.][\s\x27\x22”’）)]*$', text):
            raise CreationError('sentence_period', **locator)
        if language == 'zh-CN' and not chinese(text, short=True, source=source):
            raise CreationError('chinese_label', **locator)
    if language == 'zh-CN' and not chinese(' '.join(labels)):
        raise CreationError('chinese_caption', field='caption', correction='rewrite_caption_only')
    if sum(text.count('!') + text.count('！') for text in labels) > 1:
        raise CreationError('exclamation_limit', field='caption')
    if units(fixed + ' ' + ' '.join(labels)) > 40:
        raise CreationError('visible_text_limit', field='caption', correction='shorten_added_text')


def inspect_media(path, enforce_limits=True):
    from PIL import Image
    path = Path(path)
    size = path.stat().st_size
    if enforce_limits and size > LIMITS['bytes']:
        raise ValueError('Local resource limit exceeded')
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
        frame = image.convert('RGBA')
        frame.info.clear()
        frame.save(target, format='PNG')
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
                frame = Image.alpha_composite(image.convert('RGBA'), layer)
                frame.info.clear()
                frame.save(target, format='PNG')
            else:
                with open(target, 'wb') as stream:
                    for index, duration in enumerate(meta['durations_ms']):
                        image.seek(index)
                        frame = Image.alpha_composite(image.convert('RGBA'), layer)
                        frame.info.clear()
                        palette = GifImagePlugin._normalize_mode(frame)
                        params = dict(duration=duration, disposal=2, optimize=False)
                        if 'transparency' in palette.info:
                            params['transparency'] = palette.info['transparency']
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
    """Adapter must enforce cancellation and 900s deadline before raising TimeoutError.

    Only confirmed-ended timeouts retry, with the very same payload object.
    Credentials and model execution belong to the user's host, never this helper.
    """
    with MODEL_SLOTS:
        for attempt in range(2):
            try:
                return adapter(payload, timeout_seconds=900, tools_enabled=False)
            except TimeoutError as error:
                if attempt or not getattr(error, 'confirmed_ended', False):
                    raise


def comparison_inputs(request_id, variants):
    from PIL import Image
    order = 'BA' if hashlib.sha256(request_id.encode()).digest()[0] % 2 else 'AB'
    fingerprint = hashlib.sha256(request_id.encode())
    images = []
    for label in order:
        variant = variants['AB'.index(label)]
        path = Path(variant['image'])
        fingerprint.update(label.encode() + hashlib.sha256(path.read_bytes()).digest())
        with Image.open(path) as image:
            full = image.convert('RGBA')
            full.info.clear()
            mobile = full.resize((360, max(1, round(360 * full.height / full.width))), Image.Resampling.LANCZOS)
            for size, view in [('mobile', mobile), ('full', full)]:
                buffer = BytesIO()
                view.save(buffer, format='PNG')
                images.append((label + '-' + size + '.png', buffer.getvalue()))
    return dict(pair=fingerprint.hexdigest(), images=images)


def scored(verdict, pair):
    if (not isinstance(verdict, dict) or verdict.get('status') != 'completed' or verdict.get('pair') != pair or
            not isinstance(verdict.get('model'), str) or not verdict['model'].strip()):
        raise CreationError('comparison_binding')
    if type(verdict.get('different_templates')) is not bool:
        raise CreationError('missing_template_verdict')
    scores, details = [], {}
    for label in 'AB':
        row = verdict.get(label)
        points = row.get('points') if isinstance(row, dict) else None
        if not isinstance(points, dict) or set(points) != set(RUBRIC) or any(
                type(points[name]) is not int or not 0 <= points[name] <= cap for name, cap in RUBRIC.items()):
            raise CreationError('invalid_score', lane=label)
        scores.append(sum(points.values()) / 10)
        details[label] = dict(points=points, reason=row.get('reason'), reason_en=row.get('reason_en'))
    for row in [verdict, *details.values()]:
        if any(not isinstance(row.get(key), str) or not row[key].strip() for key in ('reason', 'reason_en')):
            raise CreationError('missing_comparison_reason')
    if scores[0] == scores[1]:
        if verdict.get('tie_break') not in ('A', 'B'):
            raise CreationError('missing_tie_break')
        winner = 'AB'.index(verdict['tie_break'])
    else:
        winner = scores.index(max(scores))
    if not verdict['different_templates']:
        if not isinstance(verdict.get('template_reason'), str) or not verdict['template_reason'].strip():
            raise CreationError('missing_template_reason')
        raise CreationError('duplicate_original')
    return dict(details, scores=scores, winner=winner, reason=verdict['reason'], reason_en=verdict['reason_en'],
                model=verdict['model'], pair=pair, different_templates=True)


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
    lane = None
    try:
        for index in range(cfg['variant_count']):
            lane = 'AB'[index]
            # Each lane receives the complete original input, never another lane's joke.
            variant = make_variant(index, context, mode, Budget(), [v['template'] for v in result['variants']])
            actual = inspect_media(variant['image'])
            if (actual['format'] == 'GIF') != (mode == 'gif'):
                raise ValueError('Chosen media failed; static fallback is forbidden')
            if any(identities(variant['template']) & identities(v['template']) for v in result['variants']):
                raise CreationError('duplicate_identity')
            variant.update(humor_score=None, media=actual)
            result['variants'].append(variant)
        if cfg['scoring']:
            lane = None
            production_end = time.monotonic()
            comparison_start = production_end
            if compare is None:
                raise CreationError('missing_comparison')
            inputs = comparison_inputs(request_id, result['variants'])
            verdict = scored(compare(context, inputs), inputs['pair'])
            for variant, score in zip(result['variants'], verdict['scores']):
                variant['humor_score'] = score
            result.update(comparison=verdict, recommended_variant=verdict['winner'])
            comparison_end = time.monotonic()
        result['status'] = 'ready_for_delivery'
    except Exception as error:
        result['failure'] = failure(error, 'comparison' if comparison_start else 'production', lane)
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
