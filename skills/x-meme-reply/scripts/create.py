"""Build private candidate lists, optional judge inputs, and a minimal delivery folder."""
import argparse
import html
import json
from pathlib import Path
import re
import sqlite3
import tempfile
import time

import meme_runtime as runtime
from layout import overlay
from templates import history, media_path, shortlist


SENSITIVE = re.compile(
    r'(?i)(?:[a-z][a-z0-9+.-]*://|www\.|[\w.+-]+@[\w.-]+\.[a-z]{2,}|[@＠][\w_]+|[/\\](?:users|home|private|tmp|var|volumes|mnt)[/\\]'
    r'|[a-z]:[/\\]|(?:^|\s)~/|\b(?:bearer\s+|sk-|gh[pousr]_|github_pat_|xox[baprs]-)[\w.-]{8,}'
    r'|(?:token|password|passwd|api[_-]?key|cookie|secret|authorization)\s*[:=]|-----BEGIN [\w ]*PRIVATE KEY'
    r'|(?<!\d)1[3-9]\d{9}(?!\d)|[\x00-\x08\x0b-\x1f\x7f\u202a-\u202e\u2066-\u2069])')


def public(value):
    if not isinstance(value, str) or not value.strip() or SENSITIVE.search(value):
        raise ValueError('Missing or sensitive delivery text')
    escaped = html.escape(value, quote=False)
    return re.sub(r'([\\`*_{}\[\]()#+!|>~])', r'\\\1', escaped).replace('\n', '<br>')


def candidates(request, manifest, history_path):
    cfg = runtime.config(request)
    key = request['request_id']
    kind = runtime.choose_media(key, cfg)
    recent = history(history_path)
    pools = {}
    for label in 'AB'[:cfg['variant_count']]:
        pool = shortlist(manifest, kind, request['query'], request['language'], key,
                         label if cfg['variant_count'] == 2 else None, recent, pools.get('A', []))
        if len(pool) < 3:
            raise ValueError('Insufficient relevant originals')
        pools[label] = pool
    return kind, pools


def compact(pools):
    keys = ('sha256', 'path', 'width', 'height', 'content_summary_zh', 'suitable_scenarios',
            'unsuitable_scenarios', 'roles_emotions', 'reversal_mechanism', 'text_regions',
            'fixed_visible_text', 'observed_fixed_visible_text')
    return {label: [{key: row[key] for key in keys if key in row} for row in rows]
            for label, rows in pools.items()}


def selected(plan, pool):
    options = {row['sha256']: row for row in pool}
    inspected = set(plan['compared'])
    if len(inspected) < 3 or not inspected.issubset(options) or plan['selected'] not in inspected:
        raise ValueError('Compare three actual candidates and choose one of them')
    row = options[plan['selected']]
    if plan.get('fixed_confirmed') is not True or not isinstance(plan.get('fixed'), str):
        raise ValueError('Observe all fixed words on the original')
    if plan['fixed']:
        public(plan['fixed'])
    for key in ('translation', 'joke_zh', 'joke_en'):
        public(plan[key])
    captions = [label['text'] for label in plan['labels']]
    for text in captions:
        public(text)
    runtime.validate_text(plan['fixed'], captions)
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


def execute(action, request, manifest, history_path, output=None, font=None, verdict=None):
    start = time.monotonic()
    cfg = runtime.config(request)
    key = request['request_id']
    if action == 'ack':
        return acknowledge(request, manifest, history_path, output, verdict)
    kind, pools = candidates(request, manifest, history_path)
    if action == 'candidates':
        return dict(mode=kind, candidates=compact(pools))
    if action not in ('preview', 'render') or not output or not font:
        raise ValueError('Missing output or font')
    if (action == 'preview' and not cfg['scoring']) or (verdict is not None and not cfg['scoring']):
        raise ValueError('Judge inputs require explicit pair scoring')
    if output.exists() or output.is_symlink():
        raise FileExistsError('Output must be new')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temporary:
        staging = Path(temporary) / 'results'
        staging.mkdir(mode=0o700)

        def make(index, context, mode, budget, excluded):
            label = 'AB'[index]
            plan = context['variants'][label]
            budget.take('lookup')
            row = selected(plan, pools[label])
            budget.take('content')
            source = media_path(manifest.resolve().parent, row)
            meta = runtime.inspect_media(source)
            if meta['sha256'] != row['sha256'] or meta != row['technical']:
                raise ValueError('Template verification failed')
            layer = overlay((meta['width'], meta['height']), plan['labels'], font, plan.get('protect', []))
            target = staging / (label + ('.gif' if mode == 'gif' else '.png'))
            runtime.render(source, layer, target)
            return dict(image=str(target), template=row)

        if action == 'preview':
            pair = runtime.comparison_inputs(key, [make(index, request, kind, runtime.Budget(), []) for index in range(2)])
            preview = Path(temporary) / 'preview'
            preview.mkdir(mode=0o700)
            for name, image in pair['images']:
                (preview / name).write_bytes(image)
            preview.rename(output)
            return dict(pair=pair['pair'], order=[name for name, _ in pair['images']])
        result = runtime.complete(key, cfg, request, make, (lambda *_: verdict) if verdict else None)
        if result['status'] != 'ready_for_delivery':
            return dict(status='incomplete', failure=result['failure'])
        text = report(request, kind, result['variants'], result['comparison'], time.monotonic()-start)
        (staging / 'report.md').write_text(text, encoding='utf-8')
        staging.rename(output)
    return dict(status='ready_for_delivery', files=sorted(path.name for path in output.iterdir()))


def acknowledge(request, manifest, history_path, output, verdict):
    from templates import load_library, visual_hashes
    from PIL import Image
    cfg = runtime.config(request)
    key = request['request_id']
    kind = runtime.choose_media(key, cfg)
    rows = {row['sha256']: row for row in load_library(manifest, kind)}
    text = (output / 'report.md').read_text(encoding='utf-8')
    variants = []
    for label in 'AB'[:cfg['variant_count']]:
        row = rows[request['variants'][label]['selected']]
        source = media_path(manifest.resolve().parent, row)
        if kind == 'static':
            with Image.open(source) as template:
                row['_visual'] = visual_hashes(template)
        path = output / (label + ('.gif' if kind == 'gif' else '.png'))
        if any(f'`{value}`' not in text for value in (row['sha256'], runtime.inspect_media(path)['sha256'])):
            raise ValueError('Delivered image differs from report')
        variants.append(dict(image=path, template=row))
    chosen = [variant['template'] for variant in variants]
    lost = []
    if cfg['scoring']:
        outcome = runtime.scored(verdict, runtime.comparison_inputs(key, variants)['pair'])
        if '## 比较 · 推荐 ' + 'AB'[outcome['winner']] not in text:
            raise ValueError('Comparison differs from report')
        lost.append(chosen.pop(1-outcome['winner']))
    history(history_path, key, chosen, lost)
    return dict(status='recorded')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['candidates', 'preview', 'render', 'ack'])
    for name in ['plan', 'manifest', 'history', 'out', 'font', 'verdict']:
        parser.add_argument('--' + name, type=Path, required=name in ('plan', 'manifest', 'history'))
    args = parser.parse_args()
    try:
        result = execute(args.action, json.loads(args.plan.read_bytes()), args.manifest, args.history,
                         args.out, args.font, json.loads(args.verdict.read_bytes()) if args.verdict else None)
    except (ValueError, KeyError, TypeError, OSError, IndexError, AttributeError, sqlite3.Error) as error:
        result = dict(status='incomplete', failure=type(error).__name__, stage=args.action)
    print(json.dumps(result, ensure_ascii=False))
    return int(result.get('status') == 'incomplete')


if __name__ == '__main__':
    raise SystemExit(main())
