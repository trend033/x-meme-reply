"""Build private candidate lists, optional judge inputs, and a minimal delivery folder."""
import argparse
import hashlib
import html
import json
from pathlib import Path
import re
import sqlite3
import tempfile
import time

import attempts
import meme_runtime as runtime
from layout import overlay
from templates import history, load_library, media_path, shortlist, visual_hashes


SENSITIVE = re.compile(
    r'(?i)(?:[a-z][a-z0-9+.-]*://|www\.|[\w.+-]+@[\w.-]+\.[a-z]{2,}|[@＠][\w_]+|[/\\](?:users|home|private|tmp|var|volumes|mnt)[/\\]'
    r'|[a-z]:[/\\]|(?:^|\s)~/|\b(?:bearer\s+|sk-|gh[pousr]_|github_pat_|xox[baprs]-)[\w.-]{8,}'
    r'|(?:token|password|passwd|api[_-]?key|cookie|secret|authorization)\s*[:=]|-----BEGIN [\w ]*PRIVATE KEY'
    r'|(?<!\d)1[3-9]\d{9}(?!\d)|[\x00-\x08\x0b-\x1f\x7f\u202a-\u202e\u2066-\u2069])')


def public(value):
    if not isinstance(value, str) or not value.strip() or SENSITIVE.search(value):
        raise runtime.CreationError('unsafe_delivery_text')
    escaped = html.escape(value, quote=False)
    return re.sub(r'([\\`*_{}\[\]()#+!|>~])', r'\\\1', escaped).replace('\n', '<br>')


def candidates(request, manifest, history_path, state=None, library=None):
    cfg = runtime.config(request)
    key = request['request_id']
    kind = runtime.choose_media(key, cfg)
    library = load_library(manifest, kind) if library is None else library
    rows = {row['sha256']: row for row in library}
    recent = history(history_path, library=library)
    lanes = state['lanes'] if state is not None else {}
    pools = {}
    for label in 'AB'[:cfg['variant_count']]:
        lane = lanes.setdefault(label, {})

        def lookup():
            excluded = list(pools.get('A', []))
            if 'avoid' in lane:
                excluded.append(dict(rows[lane['avoid']], _visual=lane['avoid_visual']))
                other = lanes['B' if label == 'A' else 'A']
                excluded.append(dict(rows[other['selected']], _visual=dict(other['pool'])[other['selected']]))
            return shortlist(manifest, kind, request['query'], request['language'], key,
                             label if cfg['variant_count'] == 2 else None, recent, excluded, library=library)

        try:
            pool = attempts.pool_for(lane, request['query'], rows, recent, lookup)
        except runtime.CreationError as error:
            error.details['lane'] = label
            raise
        if len(pool) < 3:
            raise runtime.CreationError('insufficient_originals', lane=label)
        pools[label] = pool
    return kind, pools


def compact(pools):
    keys = ('sha256', 'path', 'width', 'height', 'content_summary_zh', 'suitable_scenarios',
            'unsuitable_scenarios', 'roles_emotions', 'reversal_mechanism', 'text_regions',
            'fixed_visible_text', 'observed_fixed_visible_text')
    return {label: [{key: row[key] for key in keys if key in row} for row in rows]
            for label, rows in pools.items()}


def selected(plan, pool, language, source):
    options = {row['sha256']: row for row in pool}
    inspected = set(plan['compared'])
    if len(inspected) < 3 or not inspected.issubset(options) or plan['selected'] not in inspected:
        raise runtime.CreationError('candidate_mismatch')
    row = options[plan['selected']]
    if plan.get('fixed_confirmed') is not True or not isinstance(plan.get('fixed'), str):
        raise runtime.CreationError('fixed_text_required')
    if plan['fixed']:
        public(plan['fixed'])
    for key in ('translation', 'joke_zh', 'joke_en'):
        public(plan[key])
    captions = [label['text'] for label in plan['labels']]
    try:
        runtime.validate_text(plan['fixed'], captions, language=language, source=source)
    except runtime.CreationError as error:
        if 'index' in error.details:
            role = plan['labels'][error.details['index']].get('role')
            roles = ('actor_label', 'object_label', 'top_text', 'bottom_text', 'setup', 'punchline')
            error.details['role'] = role if role in roles else 'label'
        raise
    for text in captions:
        public(text)
    return row


def report(request, kind, variants, verdict, seconds):
    lines = ['# Meme 制作报告 · 已制作，未发布', '',
             f"模式：{runtime.config(request)['media_mode']} → {kind} · {len(variants)} 张",
             '', '无成图后独立审核。']
    if not verdict:
        lines.extend(['', '比较评分：未执行；无推荐。'])
    for label, variant in zip('AB', variants):
        plan = request['variants'][label]
        meta = variant['media']
        filename = Path(variant['image']).name
        lines.extend(['', '## ' + label, '', f'![{label}]({filename})', '',
                      f"{meta['format']} · {meta['width']} × {meta['height']} · {meta['bytes']} bytes",
                      '', f"成图 SHA-256：`{meta['sha256']}`",
                      '', f"原模板 SHA-256：`{variant['template']['sha256']}`"])
        if kind == 'gif':
            lines.extend(['', f"动画：{meta['frame_count']} 帧 · {meta['duration_ms']} ms · loop={meta['loop']}"])
        lines.extend(['', '固定字：' + (public(plan['fixed']) if plan['fixed'] else '无'),
                      '', '新增图字：' + ' / '.join(public(item['text']) for item in plan['labels']),
                      '', '图字对译：' + public(plan['translation']),
                      '', '笑点：' + public(plan['joke_zh']), '', 'Joke: ' + public(plan['joke_en'])])
        if verdict:
            detail = verdict[label]
            points = ' · '.join(f'{key} {detail["points"][key]}/{cap}' for key, cap in runtime.RUBRIC.items())
            lines.extend(['', f"评分：{variant['humor_score']:.1f}/10 · {points}", '',
                          public(detail['reason']), '', public(detail['reason_en'])])
    if verdict:
        lines.extend(['', '## 比较 · 推荐 ' + 'AB'[verdict['winner']], '',
                      public(verdict['reason']), '', public(verdict['reason_en'])])
    lines.extend(['', f'本地选图、渲染和文件校验：{seconds/60:.4f} 分钟（不含宿主推理）。'])
    for stage, title in [('source', '理解素材'), ('writing', '文案与布局'), ('comparison', '真实比较')]:
        if stage == 'comparison' and not verdict:
            continue
        duration = request.get('minutes', {}).get(stage)
        if duration is not None and (type(duration) not in (int, float) or not 0 <= duration < float('inf')):
            raise ValueError('Invalid stage time')
        lines.extend(['', title + ('：未记录' if duration is None else f'：{duration:.4f} 分钟')])
    return '\n'.join(lines) + '\n'


ERRORS = (ValueError, KeyError, TypeError, OSError, IndexError, AttributeError, sqlite3.Error)


def execute(action, request, manifest, history_path, output=None, font=None, verdict=None, source=''):
    if action in ('preview', 'render'):
        if not output or not font:
            raise ValueError('Missing output or font')
        if output.exists() or output.is_symlink():
            raise FileExistsError('Output must be new')
    with attempts.workspace(history_path, request['request_id']) as (state, folder):
        try:
            cfg = runtime.config(request)
            attempts.bind(state, cfg, manifest, source, action)
            if (action == 'preview' and not cfg['scoring']) or (verdict is not None and not cfg['scoring']):
                raise runtime.CreationError('scoring_disabled')
            if action == 'ack':
                return acknowledge(request, manifest, history_path, output, verdict, source, state, folder)
            if state.get('delivered'):
                raise runtime.CreationError('already_delivered')
            return produce(action, request, manifest, history_path, output, font, verdict, source, state, folder)
        except ERRORS as error:
            return attempts.incomplete(state, runtime.failure(error, action))


def produce(action, request, manifest, history_path, output, font, verdict, source, state, folder):
    start = time.monotonic()
    cfg = runtime.config(request)
    key = request['request_id']
    kind = runtime.choose_media(key, cfg)
    library = load_library(manifest, kind)
    kind, pools = candidates(request, manifest, history_path, state, library)
    if action == 'candidates':
        replacement = state.get('replacement')
        return dict(mode=kind, candidates=compact({replacement: pools[replacement]} if replacement else pools))
    if action not in ('preview', 'render'):
        raise runtime.CreationError('invalid_action')
    if state.get('accepted') and state['accepted'] != attempts.fingerprint(verdict):
        raise runtime.CreationError('comparison_changed')
    for label, lane in state['lanes'].items():
        if lane.get('image') and lane['plan'] != attempts.fingerprint(request['variants'][label]):
            raise runtime.CreationError('retained_plan_changed', lane=label)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temporary:
        staging = Path(temporary) / 'results'
        staging.mkdir(mode=0o700)

        def make(index, context, mode, budget, excluded):
            label = 'AB'[index]
            lane = state['lanes'][label]
            plan = context['variants'][label]
            attempts.start(lane, plan)
            try:
                row = selected(plan, pools[label], request['language'], source)
            except runtime.CreationError as error:
                if 'index' in error.details:
                    lane['index'] = error.details['index']
                    lane['correction'] = attempts.correction_key(plan, lane['index'])
                raise
            target = staging / (label + ('.gif' if mode == 'gif' else '.png'))
            original = media_path(manifest.resolve().parent, row)
            if lane.get('image'):
                cached = folder / target.name
                if cached.is_symlink() or runtime.inspect_media(cached)['sha256'] != lane['image']:
                    raise runtime.CreationError('retained_image_changed')
                target.write_bytes(cached.read_bytes())
            else:
                meta = runtime.inspect_media(original)
                if meta != row['technical']:
                    raise runtime.CreationError('template_verification')
                try:
                    layer = overlay((meta['width'], meta['height']), plan['labels'], font, plan.get('protect', []))
                except ValueError as error:
                    raise runtime.CreationError('caption_layout') from error
                image = runtime.render(original, layer, target)['sha256']
                if image == lane.get('previous_image'):
                    raise runtime.CreationError('original_unchanged')
                with tempfile.NamedTemporaryFile(dir=folder, delete=False) as cache:
                    cache.write(target.read_bytes())
                Path(cache.name).replace(folder / target.name)
                lane.update(selected=row['sha256'], image=image)
            return dict(image=str(target), template=row)

        if action == 'preview':
            variants = []
            for index, label in enumerate('AB'):
                try:
                    variants.append(make(index, request, kind, None, []))
                except ERRORS as error:
                    return attempts.incomplete(state, runtime.failure(error, 'production', label))
            pair = runtime.comparison_inputs(key, variants)
            if pair['pair'] == state.get('rejected', {}).get('pair'):
                raise runtime.CreationError('rejected_pair')
            state['pair'] = pair['pair']
            preview = Path(temporary) / 'preview'
            preview.mkdir(mode=0o700)
            for name, image in pair['images']:
                (preview / name).write_bytes(image)
            preview.rename(output)
            return dict(pair=pair['pair'], order=[name for name, _ in pair['images']])
        def compare(context, inputs):
            if inputs['pair'] != state['pair']:
                raise runtime.CreationError('comparison_binding')
            return verdict

        result = runtime.complete(key, cfg, request, make, compare if verdict else None)
        if result['status'] != 'ready_for_delivery':
            cause = result['failure']
            if cause['stage'] == 'comparison' and cause.get('code') == 'duplicate_original':
                return attempts.reject_pair(state, pools, verdict)
            return attempts.incomplete(state, cause)
        if cfg['scoring']:
            state['accepted'] = attempts.fingerprint(verdict)
        text = report(request, kind, result['variants'], result['comparison'], time.monotonic()-start)
        (staging / 'report.md').write_text(text, encoding='utf-8')
        live = history(history_path, library=library)
        for variant in result['variants']:
            row = variant['template']
            if live.excludes(row, row['_visual']):
                raise runtime.CreationError('original_no_longer_available')
        staging.rename(output)
        state['report'] = hashlib.sha256(text.encode('utf-8')).hexdigest()
    return dict(status='ready_for_delivery', files=sorted(path.name for path in output.iterdir()))


def acknowledge(request, manifest, history_path, output, verdict, source, state, folder):
    from PIL import Image
    cfg = runtime.config(request)
    key = request['request_id']
    kind = runtime.choose_media(key, cfg)
    library = load_library(manifest, kind)
    rows = {row['sha256']: row for row in library}
    text = (output / 'report.md').read_text(encoding='utf-8')
    if hashlib.sha256(text.encode('utf-8')).hexdigest() != state.get('report'):
        raise runtime.CreationError('unbound_delivery')
    variants = []
    for label in 'AB'[:cfg['variant_count']]:
        lane = state['lanes'][label]
        plan = request['variants'][label]
        if attempts.fingerprint(plan) != lane['plan']:
            raise runtime.CreationError('retained_plan_changed', lane=label)
        row = selected(plan, [rows[signature] for signature, _ in lane['pool']], request['language'], source)
        original = media_path(manifest.resolve().parent, row)
        if kind == 'static':
            with Image.open(original) as template:
                row['_visual'] = visual_hashes(template)
        path = output / (label + ('.gif' if kind == 'gif' else '.png'))
        if runtime.inspect_media(path)['sha256'] != lane['image']:
            raise runtime.CreationError('delivered_image_changed', lane=label)
        variants.append(dict(image=path, template=row))
    chosen = [variant['template'] for variant in variants]
    lost = []
    if cfg['scoring']:
        if state.get('accepted') != attempts.fingerprint(verdict):
            raise runtime.CreationError('comparison_changed')
        outcome = runtime.scored(verdict, runtime.comparison_inputs(key, variants)['pair'])
        if '## 比较 · 推荐 ' + 'AB'[outcome['winner']] not in text:
            raise ValueError('Comparison differs from report')
        lost.append(chosen.pop(1-outcome['winner']))
    history(history_path, key, chosen, lost, library=library)
    state['delivered'] = True
    for variant in variants:
        (folder / variant['image'].name).unlink(missing_ok=True)
    return dict(status='recorded')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['candidates', 'preview', 'render', 'ack'])
    for name in ['plan', 'manifest', 'history', 'out', 'font', 'verdict', 'source']:
        parser.add_argument('--' + name, type=Path, required=name in ('plan', 'manifest', 'history'))
    args = parser.parse_args()
    try:
        result = execute(args.action, json.loads(args.plan.read_bytes()), args.manifest, args.history,
                         args.out, args.font, json.loads(args.verdict.read_bytes()) if args.verdict else None,
                         args.source.read_text(encoding='utf-8') if args.source else '')
    except ERRORS as error:
        result = dict(status='incomplete', failure=runtime.failure(error, args.action))
    print(json.dumps(result, ensure_ascii=False))
    return int(result.get('status') == 'incomplete')


if __name__ == '__main__':
    raise SystemExit(main())
