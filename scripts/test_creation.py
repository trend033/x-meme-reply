"""Offline tests with synthetic templates, a local font and fixture verdicts only."""
import json
import os
from pathlib import Path
import random
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw, ImageFont, ImageOps, PngImagePlugin

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'skills/x-meme-reply/scripts'))
import create
import layout
import templates
from create import runtime


class Creation(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.manifest = self.root / 'manifest.json'
        self.history = self.root / 'test.sqlite'
        self.out = self.root / 'delivery'
        self.request = dict(request_id='example-run', query='wallet money', language='en')
        self.font = ImageFont.load_default(size=20)
        self.font_path = self.root / 'font.ttf'
        self.font_path.write_bytes(self.font.font_bytes)

    def library(self, kind='static'):
        rows = []
        for index in range(30):
            path = self.root / (str(index) + ('.gif' if kind == 'gif' else '.png'))
            canvas = Image.new('RGB', (360, 210), 'navy')
            draw = ImageDraw.Draw(canvas)
            generator = random.Random(index)
            for _ in range(20):
                draw.circle((generator.randrange(360), generator.randrange(210)), 12, fill='gold')
            if kind == 'gif':
                canvas.save(path, save_all=True, append_images=[ImageOps.mirror(canvas)], duration=[50, 80],
                            loop=2, comment=b'private-data')
            else:
                info = PngImagePlugin.PngInfo()
                info.add_text('Comment', 'private-data')
                canvas.save(path, pnginfo=info)
            meta = runtime.inspect_media(path)
            rows.append(dict(id=str(index), sha256=meta['sha256'], width=360, height=210, path=path.name,
                             name='wallet ' + chr(65+index), technical=meta, language_preference='en',
                             suitable_scenarios=['money'], technical_eligible=True))
        self.manifest.write_text(json.dumps(dict(media_kind=kind, count=len(rows), templates=rows)))
        return rows

    def plan(self):
        pool = create.candidates(self.request, self.manifest, self.history)[1]
        self.request['variants'] = {}
        for label, rows in pool.items():
            self.assertGreaterEqual(len(rows), 3)
            self.request['variants'][label] = dict(compared=[row['sha256'] for row in rows[:3]],
                selected=rows[0]['sha256'], fixed='', fixed_confirmed=True, translation='钱包说不',
                labels=[dict(text='MY WALLET SAYS NO', box=[.02,.03,.98,.5])],
                joke_zh='钱包拒绝了。', joke_en='The wallet refuses.')
        return pool

    def run_action(self, action='render', verdict=None, out=None, source=''):
        return create.execute(action, self.request, self.manifest, self.history, out or self.out,
                              self.font_path, verdict, source)

    def comparison(self, preview, distinct):
        detail = dict(points=dict(runtime.RUBRIC), reason='示例', reason_en='Fixture')
        return dict(status='completed', model='fixture', reason='示例', reason_en='Fixture',
                    different_templates=distinct, template_reason='不同底图' if distinct else '同底图镜像',
                    pair=preview['pair'], A=detail, B=dict(detail, points=dict(runtime.RUBRIC, voice=12)))

    def scored_plan(self, kind='static'):
        self.library(kind)
        self.request.update(variant_count=2, scoring=True, media_mode=kind)
        self.plan()

    def replace(self, failure):
        label = failure['repair']['lane']
        pools = self.run_action('candidates')['candidates']
        self.assertEqual(list(pools), [label])
        compared = [row['sha256'] for row in pools[label][:3]]
        plan = self.request['variants'][label]
        self.assertNotIn(plan['selected'], compared)
        plan.update(compared=compared, selected=compared[0])
        return self.run_action('preview', out=self.root / 'repaired')

    def test_single_export_and_history(self):
        self.library()
        pool = self.plan()
        self.assertEqual(pool, self.plan())
        self.assertEqual(self.run_action()['files'], ['A.png', 'report.md'])
        self.assertFalse(self.history.exists())
        report = (self.out / 'report.md').read_text(encoding='utf-8')
        self.assertNotIn('example-run', report)
        self.assertNotIn(str(self.root), report)
        self.assertNotIn(b'private-data', (self.out / 'A.png').read_bytes())
        self.assertIn('MY WALLET SAYS NO', report)
        with self.assertRaises(FileExistsError):
            self.run_action()
        self.run_action('ack')
        self.run_action('ack')
        row = pool['A'][0]
        snapshot = templates.history(self.history)
        self.assertTrue(snapshot.excludes(row))
        self.assertEqual(max(snapshot.uses.values()), 1)
        self.assertNotIn(b'example-run', self.history.read_bytes())

    def test_relative_output_uses_staged_image(self):
        self.library()
        self.plan()
        original = Path.cwd()
        try:
            os.chdir(self.root)
            destination = Path('nested') / 'result'
            result = self.run_action(out=destination)
            self.assertEqual(result['files'], ['A.png', 'report.md'])
            report = (destination / 'report.md').read_text(encoding='utf-8')
            self.assertIn(runtime.inspect_media(destination / 'A.png')['sha256'], report)
            self.assertNotIn(str(destination), report)
        finally:
            os.chdir(original)

    def test_gif_and_mixed(self):
        self.library('gif')
        self.request.update(media_mode='mixed', gif_ratio=1)
        self.plan()
        self.assertEqual(self.run_action()['files'], ['A.gif', 'report.md'])
        path = self.out / 'A.gif'
        self.assertNotIn(b'private-data', path.read_bytes())
        actual = runtime.inspect_media(path)
        self.assertEqual(actual['durations_ms'], [50, 80])
        self.assertEqual(actual['loop'], 2)

    def test_unscored_pair(self):
        self.library()
        self.request.update(variant_count=2)
        pools = self.plan()
        self.assertFalse({row['id'] for row in pools['A']} & {row['id'] for row in pools['B']})
        self.assertEqual(self.run_action()['files'], ['A.png', 'B.png', 'report.md'])
        self.run_action('ack')
        for pool in pools.values():
            self.assertTrue(templates.history(self.history).excludes(pool[0]))

    def test_pair_binding_scoring_and_privacy(self):
        self.library()
        self.request.update(variant_count=2, scoring=True)
        pools = self.plan()
        preview = self.run_action('preview', out=self.root / 'previews')
        self.assertEqual(len(preview['order']), 4)
        self.assertTrue(preview['order'][0].endswith('mobile.png'))
        verdict = self.comparison(preview, True)
        self.assertEqual(self.run_action()['status'], 'incomplete')
        self.assertEqual(self.run_action(verdict=dict(verdict, pair='wrong'))['status'], 'incomplete')
        plan = self.request['variants']['B']['labels'][0]
        previous = plan['text']
        plan['text'] = 'DIFFERENT CAPTION'
        self.assertEqual(self.run_action(verdict=verdict)['status'], 'incomplete')
        plan['text'] = previous
        self.assertFalse(self.out.exists())
        self.assertEqual(self.run_action(verdict=verdict)['files'], ['A.png', 'B.png', 'report.md'])
        report = (self.out / 'report.md').read_text(encoding='utf-8')
        self.assertIn('推荐 A', report)
        self.assertIn('9.7/10', report)
        self.run_action('ack', verdict)
        snapshot = templates.history(self.history)
        self.assertTrue(snapshot.excludes(pools['A'][0]))
        self.assertTrue(snapshot.lost & templates.identities(pools['B'][0]))

    def test_short_labels_are_not_a_language_bypass(self):
        def check(labels, source=''):
            runtime.validate_text('', labels, language='zh-CN', source=source)
        check(['我', '老板', 'CPU', '24'], '这颗CPU卖24元')
        check(['我', '你'])
        check(['预算', 'GPT4'], 'GPT4')
        for label, source in [('CPU', 'cpu'), ('AI', 'AIM'), ('CPU', 'https://example.invalid/CPU'),
                              ('AI', '@AI'), ('CPU', '#CPU'), ('THE', 'THE'), ('42', '142'), ('42', '42.5'),
                              ('42', '-42'), ('42', '42@demo.invalid'), ('GPT4', 'GPT40'), ('123456789', '123456789'),
                              ('ABCDEFG', 'ABCDEFG'), ('A', 'A'), ('我。', ''), ('你好かな', ''), ('我\u200b', '')]:
            with self.subTest(label=label, source=source), self.assertRaises(runtime.CreationError):
                check(['钱包', label], source)
        for labels in [['我'], ['我', '42'], ['AI', '42'], ['你好', '我的！', '你的！']]:
            with self.assertRaises(runtime.CreationError):
                check(labels, 'AI 42')
        with self.assertRaises(runtime.CreationError):
            runtime.validate_text('９'*39, ['我', '你'], language='zh-CN')

    def test_private_label_failure_persists_without_source_or_lookup(self):
        rows = self.library()
        for row in rows:
            row['language_preference'] = 'any'
        self.manifest.write_text(json.dumps(dict(media_kind='static', count=len(rows), templates=rows)))
        self.request.update(language='zh-CN', variant_count=2, scoring=True)
        self.plan()
        labels = self.request['variants']['A']['labels']
        labels[0].update(text='钱包')
        labels.append(dict(role='untrusted-private-role', text='PRIVATE', box=[.02,.5,.98,.98]))
        source = 'unrelated private prose'
        result = self.run_action('preview', source=source)
        reason = result['failure']
        self.assertEqual((reason['lane'], reason['field'], reason['index'], reason['role']), ('A', 'labels', 1, 'label'))
        self.assertEqual(reason['correction'], 'rewrite_label_only')
        self.assertEqual(reason['code'], 'chinese_label')
        self.assertNotIn('private', json.dumps(result).lower())
        self.assertEqual(self.run_action('preview', source='PRIVATE')['failure']['code'], 'source_changed')
        with patch.object(create, 'shortlist', side_effect=AssertionError('No extra lookup')):
            labels[0]['text'] = '他人'
            self.assertEqual(self.run_action('preview', source=source)['failure']['code'], 'rewrite_label_only')
            labels[0]['text'] = '钱包'
            labels[1]['text'] = 'OTHER'
            retry = self.run_action('preview', source=source)
            self.assertEqual(retry['first_cause'], reason)
            labels[1]['text'] = '我'
            exhausted = self.run_action('preview', source=source)
            self.assertEqual(exhausted['failure']['code'], 'content_budget')
            self.assertEqual(exhausted['first_cause'], reason)
        self.assertFalse(self.out.exists() or self.history.exists())
        for database in self.root.rglob('state.sqlite'):
            data = database.read_bytes()
            for value in [source, 'PRIVATE', self.request['request_id'], 'untrusted-private-role']:
                self.assertNotIn(value.encode(), data)

    def test_only_complete_matching_duplicate_verdict_can_replace(self):
        self.scored_plan()
        initial = self.run_action('preview', out=self.root / 'initial')
        verdict = self.comparison(initial, False)
        missing = dict(verdict)
        missing.pop('different_templates')
        for invalid in [missing, dict(verdict, different_templates=0), dict(verdict, different_templates='false'),
                        dict(verdict, pair='stale'), dict(verdict, model=''), dict(verdict, status='pending'),
                        dict(verdict, A={}), dict(verdict, B=verdict['A']), dict(verdict, reason_en=''),
                        dict(verdict, template_reason='')]:
            result = self.run_action(verdict=invalid)
            self.assertEqual(result['status'], 'incomplete')
            self.assertNotIn('repair', result)
        self.assertFalse(self.out.exists() or self.history.exists())
        self.assertEqual(self.run_action(verdict=self.comparison(initial, True))['status'], 'ready_for_delivery')
        self.assertNotIn('repair', self.run_action(verdict=verdict, out=self.root / 'rescore'))
        self.assertEqual(self.run_action('ack', verdict=verdict)['status'], 'incomplete')
        self.assertFalse(self.history.exists())

    def test_only_one_lane_changes_and_old_verdict_expires(self):
        self.scored_plan()
        initial = self.run_action('preview', out=self.root / 'initial')
        rejected = self.run_action(verdict=self.comparison(initial, False))
        self.assertEqual(rejected['failure']['code'], 'duplicate_original')
        self.assertFalse(self.out.exists() or self.history.exists())
        old = self.comparison(initial, True)
        self.assertEqual(self.run_action(verdict=old)['failure']['code'], 'preview_required')
        lane = rejected['repair']['lane']
        retained = 'A' if lane == 'B' else 'B'
        partner = self.request['variants'][retained]
        partner['fixed'] = 'TAMPER'
        guard = self.run_action('preview')
        self.assertEqual(guard['failure']['code'], 'retained_plan_changed')
        self.assertEqual(guard['first_cause'], rejected['failure'])
        partner['fixed'] = ''
        with patch.object(runtime, 'render', wraps=runtime.render) as render:
            fresh = self.replace(rejected)
            self.assertEqual(render.call_count, 1)
            self.assertNotEqual(fresh['pair'], initial['pair'])
            for name in initial['order']:
                before = (self.root / 'initial' / name).read_bytes()
                after = (self.root / 'repaired' / name).read_bytes()
                self.assertEqual(before == after, name.startswith(retained))
            self.assertEqual(self.run_action(verdict=old)['failure']['code'], 'comparison_binding')
            self.assertNotIn('repair', self.run_action(verdict=self.comparison(initial, False)))
            verdict = self.comparison(fresh, True)
            self.assertEqual(self.run_action(verdict=verdict)['files'], ['A.png', 'B.png', 'report.md'])
            self.assertEqual(render.call_count, 1)
        self.assertEqual(self.run_action('ack', old)['status'], 'incomplete')
        self.assertEqual(self.run_action('ack', verdict)['status'], 'recorded')
        self.assertEqual(self.run_action('ack', verdict)['status'], 'recorded')

    def test_second_duplicate_fails_closed_for_gif(self):
        self.scored_plan('gif')
        initial = self.run_action('preview', out=self.root / 'initial')
        rejected = self.run_action(verdict=self.comparison(initial, False))
        fresh = self.replace(rejected)
        result = self.run_action(verdict=self.comparison(fresh, False))
        self.assertNotIn('repair', result)
        self.assertEqual(result['first_cause'], rejected['failure'])
        self.assertEqual(self.run_action(verdict=self.comparison(fresh, True))['status'], 'incomplete')
        self.assertFalse(self.out.exists() or self.history.exists())

    def test_replacement_must_use_unspent_content_budget(self):
        self.scored_plan()
        for label in 'AB':
            caption = self.request['variants'][label]['labels'][0]
            caption['text'] += '.'
            error = self.run_action('preview')['failure']
            self.assertEqual((error['lane'], error['code']), (label, 'sentence_period'))
            caption['text'] = caption['text'][:-1]
        initial = self.run_action('preview', out=self.root / 'initial')
        failed = self.run_action(verdict=self.comparison(initial, False))
        self.assertEqual(failed['failure']['code'], 'no_replacement_budget')
        self.assertEqual(failed['first_cause']['code'], 'duplicate_original')
        self.assertNotIn('repair', failed)
        self.assertFalse(self.out.exists() or self.history.exists())

    def test_only_available_lane_can_replace_even_if_it_won(self):
        self.scored_plan()
        caption = self.request['variants']['B']['labels'][0]
        caption['text'] += '.'
        self.assertEqual(self.run_action('preview')['failure']['lane'], 'B')
        caption['text'] = caption['text'][:-1]
        initial = self.run_action('preview', out=self.root / 'initial')
        result = self.run_action(verdict=self.comparison(initial, False))
        self.assertEqual(result['repair']['lane'], 'A')
        self.assertIn('pair', self.replace(result))

    def test_limited_lookup_and_binding(self):
        self.library()
        for query in ('xyz', 'zzz'):
            self.request['query'] = query
            self.assertEqual(self.run_action('candidates')['failure']['code'], 'insufficient_originals')
        self.request['query'] = 'money'
        self.assertEqual(self.run_action('candidates')['failure']['code'], 'lookup_budget')
        self.request['language'] = 'zh-CN'
        self.assertEqual(self.run_action('candidates')['failure']['code'], 'request_changed')

    def test_canonical_bridges_and_legacy_history(self):
        rows = self.library()
        rows[0]['canonical_template_id'] = 'shared'
        rows[1].update(canonical_template_id='shared', variant_of=rows[2]['id'], technical_eligible=False)
        rows[2]['variant_of'] = rows[3]['id']
        rows[3]['variant_of'] = rows[2]['id']
        rows[4]['series_id'] = rows[3]['series_id'] = 'group'
        legacy = [dict(sha256=rows[index]['sha256']) for index in (0, 3)]
        rows = templates.bind_originals(rows)
        self.assertEqual(len({row['_original'] for row in rows}), 27)
        self.assertEqual(rows[0]['_original'], rows[3]['_original'])
        lanes = [templates.shortlist(self.manifest, 'static', 'money', 'en', 'seed', label,
                                     library=rows[:4]) for label in 'AB']
        self.assertEqual(sum(map(len, lanes)), 1)
        now = templates.DAY * 100
        events = [dict(at=now-2*templates.DAY, ids=templates.identities(row), lost=False,
                       visual=[], series=[]) for row in legacy]
        events.append(dict(at=now-1, ids=templates.identities(legacy[1]), lost=True))
        recent = templates.History(events, now, rows)
        self.assertTrue(recent.excludes(rows[2]))
        self.assertFalse(recent.excludes(rows[4]))
        self.assertEqual(recent.uses[templates.digest('source:' + rows[0]['sha256'])], 2)
        self.assertTrue(recent.lost & templates.identities(legacy[0]))
        self.assertFalse(templates.History(events, now+2*templates.DAY, rows).lost)
        templates.history(self.history, 'old', legacy[:1])
        self.assertTrue(templates.history(self.history, library=rows).excludes(rows[3]))
        with self.assertRaises(ValueError):
            templates.history(self.history, 'new', [rows[3]], library=rows)
        with self.assertRaises(ValueError):
            templates.history(self.root / 'other.sqlite', 'both', [rows[0]], [rows[3]], library=rows)

    def test_intervening_delivery_invalidates_preview(self):
        self.scored_plan()
        preview = self.run_action('preview', out=self.root / 'initial')
        signature = self.request['variants']['A']['selected']
        templates.history(self.history, 'other-request', [dict(sha256=signature)])
        self.assertEqual(self.run_action(verdict=self.comparison(preview, True))['status'], 'incomplete')
        self.assertFalse(self.out.exists())

    def test_private_output_rejected(self):
        self.library()
        self.plan()
        self.request['variants']['A']['joke_en'] = 'See https://example.invalid/private'
        self.assertEqual(self.run_action()['status'], 'incomplete')
        self.assertFalse(self.out.exists())
        self.assertFalse(self.history.exists())
        for item in ['@demo', 'private@example.invalid', 'token' + '=value', 'C:\\folder\\file',
                     'file' + ':///demo/file', 'C:/folder/file', '＠demo']:
            with self.assertRaises(ValueError):
                create.public(item)
        self.assertNotIn('<img', create.public('<img src="x">'))

    def test_mirror_and_escape(self):
        row = self.library()[0]
        source = templates.media_path(self.root, row)
        with Image.open(source) as image:
            previous = {int(value, 16) for value in templates.visual_hashes(image)}
            self.assertTrue(templates.near_duplicate(templates.visual_hashes(ImageOps.mirror(image)), previous))
        with self.assertRaises(ValueError):
            templates.media_path(self.root, dict(row, path=str(source)))
        with self.assertRaises(ValueError):
            templates.media_path(self.root, dict(row, sha256='incorrect'))

    def test_word_protection_and_clipping(self):
        text = '今天支付12.5万元，计划用AI模型'
        allowed = set(layout.breaks(text, ['AI模型']))
        for word in ('12.5万元', 'AI模型', '计划'):
            start = text.index(word)
            self.assertFalse(allowed.intersection(range(start+1, start+len(word))))
        self.assertNotIn(text.index('，'), allowed)
        with self.assertRaises(ValueError):
            layout.overlay((360, 300), [dict(text='WALLET', box=[0,0,.05,.1])], self.font_path)

    def test_delivery_windows(self):
        now = 500 * templates.DAY
        rows = [dict(id=str(index), name='example') for index in range(301)]
        events = [dict(at=now-10*templates.DAY+index, ids=templates.identities(row),
                       series=templates.series(row), visual=[], lost=False) for index,row in enumerate(rows)]
        self.assertFalse(templates.History(events, now).excludes(rows[0]))
        self.assertTrue(templates.History(events, now).excludes(rows[1]))
        for event in events:
            event['at'] += 4*templates.DAY
        self.assertTrue(templates.History(events, now).excludes(rows[0]))
        events[-1]['at'] = now-1
        self.assertTrue(templates.History(events, now).excludes(dict(id='other',name='example')))
        self.assertFalse(templates.History(events, now+templates.DAY).excludes(dict(id='other',name='example')))

    def test_draw_reserves_new_rare_and_defers_lost(self):
        pool = [dict(uses=index//10, lost=index==0, cost=index) for index in range(30)]
        picked = templates.draw(pool, 'seed')[:9]
        self.assertGreaterEqual(sum(entry['uses']==0 for entry in picked), 5)
        self.assertGreaterEqual(sum(entry['uses']==1 for entry in picked), 2)
        self.assertFalse(any(entry['lost'] for entry in picked))


if __name__ == '__main__':
    unittest.main()
