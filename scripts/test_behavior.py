"""Offline behavioral tests with real image files and injected model callbacks.

These tests do not claim online model quality, actual scores, or X access.
"""
import concurrent.futures
import importlib.util
from pathlib import Path
import tempfile
import threading
import time
import unittest
from PIL import Image, ImageDraw
import meme_runtime as runtime


class Behavior(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.png = self.root/'static.png'
        Image.new('RGB', (100, 100), 'red').save(self.png)
        self.gif = self.root/'source.gif'
        frames = [Image.new('RGB', (100, 100), color) for color in ('red','blue','green')]
        frames[0].save(self.gif, save_all=True, append_images=frames[1:], duration=[30,70,110], loop=3)
        self.context = dict(full_text='author premise', all_source_images=['one','two'], must_preserve=['planned'])
        self.calls=[]

    def make(self, index, context, mode, budget, excluded):
        self.assertIs(context, self.context)
        budget.take('content'); budget.take('lookup')
        self.calls.append(index)
        return dict(image=str(self.gif if mode=='gif' else self.png), template=dict(id=str(index),sha256=str(index)), joke_zh='同笑点', joke_en='same joke')

    def test_default_single_no_judge(self):
        result=runtime.complete('one',{},self.context,self.make,lambda *_:self.fail('Must not compare'))
        self.assertEqual(self.calls,[0])
        self.assertEqual(result['status'],'ready_for_delivery')
        self.assertIsNone(result['comparison'])
        self.assertIsNone(result['recommended_variant'])
        self.assertIsNone(result['variants'][0]['humor_score'])

    def test_two_off(self):
        result=runtime.complete('two',dict(variant_count=2),self.context,self.make)
        self.assertEqual(self.calls,[0,1])
        self.assertEqual(len(result['variants']),2)
        self.assertIsNone(result['recommended_variant'])
        self.assertTrue(all(v['humor_score'] is None for v in result['variants']))

    def test_two_on_and_failure(self):
        row=dict(points=dict(clarity=10,twist=15,visual=10,voice=5,share=5,specific=5),reason='测试',reason_en='fixture')
        verdict=dict(status='completed',model='test-double-not-real-model',different_templates=True,
                     A=row,B=row,tie_break='B',reason='测试',reason_en='fixture')
        def compare(context, inputs):
            self.assertIs(context,self.context)
            self.assertEqual(len(inputs['images']),4)
            self.assertTrue(inputs['images'][0][0].endswith('-mobile.png'))
            self.assertTrue(inputs['images'][1][0].endswith('-full.png'))
            return dict(verdict,pair=inputs['pair'])
        result=runtime.complete('on',dict(variant_count=2,scoring=True),self.context,self.make,compare)
        self.assertEqual(result['recommended_variant'],1)
        self.assertEqual([v['humor_score'] for v in result['variants']],[5,5])
        verdict['tie_break']=''
        result=runtime.complete('failed',dict(variant_count=2,scoring=True),self.context,self.make,compare)
        self.assertEqual(result['status'],'incomplete')
        self.assertTrue(all(v['humor_score'] is None for v in result['variants']))
        with self.assertRaises(ValueError):runtime.config(dict(scoring=True))

    def test_modes_stable_no_fallback(self):
        for mode in ('static','gif'):
            self.assertEqual(runtime.choose_media('x',dict(media_mode=mode)),mode)
        for ratio,expected in ((0,'static'),(1,'gif')):
            for i in range(100):self.assertEqual(runtime.choose_media(str(i),dict(media_mode='mixed',gif_ratio=ratio)),expected)
        selected=runtime.choose_media('stable',dict(media_mode='mixed',gif_ratio=0.4))
        for _ in range(20):self.assertEqual(runtime.choose_media('stable',dict(media_mode='mixed',gif_ratio=0.4)),selected)
        def wrong(index,context,mode,budget,excluded):
            return dict(image=str(self.png),template=dict(id='poster'))
        result=runtime.complete('gif-failed',dict(media_mode='gif'),self.context,wrong)
        self.assertEqual(result['status'],'incomplete')
        self.assertEqual(result['actual_media_mode'],'gif')
        self.assertEqual(result['variants'],[])

    def test_gif_timeline_and_overlay(self):
        layer=Image.new('RGBA',(100,100),(0,0,0,0))
        ImageDraw.Draw(layer).rectangle((10,10,20,20),fill='white')
        overlay=self.root/'layer.png';layer.save(overlay)
        output=self.root/'render.gif'
        actual=runtime.render(self.gif,overlay,output)
        self.assertEqual(actual['durations_ms'],[30,70,110])
        self.assertEqual(actual['loop'],3)
        self.assertEqual(actual['frame_count'],3)
        self.assertFalse(actual['visual_review_performed'])
        self.assertEqual(actual['reviewed_indices'],[])
        with Image.open(output) as image:
            for i in range(3):
                image.seek(i)
                self.assertEqual(image.convert('RGB').getpixel((15,15)),(255,255,255))
        proof=runtime.first_frame(self.gif,self.root/'first.png')
        self.assertFalse(proof['visual_review_performed'])
        poster=self.root/'poster.gif';Image.new('RGB',(50,50)).save(poster)
        with self.assertRaises(ValueError):runtime.inspect_media(poster)
        zero=self.root/'zero.gif'
        with Image.open(self.gif) as img:
            images=[]
            for i in range(3):img.seek(i);images.append(img.copy())
        images[0].save(zero,save_all=True,append_images=images[1:],duration=[0,30,40])
        with self.assertRaises(ValueError):runtime.inspect_media(zero)

    def test_recent300_identity(self):
        history=[dict(id=str(i),sha256='hash'+str(i)) for i in range(301)]
        self.assertTrue(runtime.available(dict(id='0'),history))
        history[0]['at']=time.time()
        self.assertFalse(runtime.available(dict(id='0'),history))
        self.assertFalse(runtime.available(dict(id='alias',source_media_sha256='hash1'),history))
        self.assertFalse(runtime.available(dict(id='transcode',canonical_template_id='1'),history))
        self.assertFalse(runtime.available(dict(id='new',aliases=['2']),history))

    def test_budget_retry_and_slots(self):
        budget=runtime.Budget()
        for kind in ('content','lookup'):
            budget.take(kind);budget.take(kind)
            with self.assertRaises(ValueError):budget.take(kind)
        payload={};seen=[]
        def adapter(value,**kwargs):
            self.assertEqual(kwargs['timeout_seconds'],900)
            seen.append(value)
            if len(seen)==1:
                error=TimeoutError();error.confirmed_ended=True;raise error
            return 'ok'
        self.assertEqual(runtime.infer(adapter,payload),'ok')
        self.assertIs(seen[0],seen[1])
        lock=threading.Lock();active=0;peak=0
        def limited(value,**kwargs):
            nonlocal active,peak
            with lock:active+=1;peak=max(peak,active)
            time.sleep(0.01)
            with lock:active-=1
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            list(pool.map(lambda _:runtime.infer(limited,{}),range(8)))
        self.assertEqual(peak,2)

    def test_text(self):
        runtime.validate_text('固定字',['这也行？'])
        with self.assertRaises(ValueError):runtime.validate_text('',['句末。'])
        with self.assertRaises(ValueError):runtime.validate_text('字'*40,['再'])

    def test_parallel_timing_null_stages(self):
        result=runtime.timing([('make',0,120),('make',60,180),('report',180,240)])
        self.assertEqual(result['total_minutes'],4)
        self.assertEqual(result['stages_minutes']['make'],3)
        result=runtime.complete('null',{},self.context,self.make)
        self.assertIsNone(result['stages'][1]['minutes'])
        self.assertIsNone(result['stages'][2]['minutes'])

    def test_no_retry_on_execution_error(self):
        attempts=[]
        def broken(payload,**kwargs):
            attempts.append(1)
            raise ValueError('model not available')
        with self.assertRaises(ValueError):runtime.infer(broken,{})
        self.assertEqual(len(attempts),1)


if __name__=='__main__':unittest.main(verbosity=2)
