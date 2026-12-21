"""Offline tests with synthetic templates, a local font and fixture verdicts only."""
import json
import os
from pathlib import Path
import random
import sys
import tempfile
import unittest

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

    def run_action(self, action='render', verdict=None, out=None):
        return create.execute(action, self.request, self.manifest, self.history, out or self.out, self.font_path, verdict)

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
        detail = dict(points=dict(runtime.RUBRIC), reason='示例', reason_en='Fixture')
        verdict = dict(status='completed', model='fixture', reason='示例', reason_en='Fixture',
                       pair=preview['pair'], A=detail, B=dict(detail, points=dict(runtime.RUBRIC, voice=12)))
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
