import os
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import json
import re
import kit as k
from workflows import engine as e

class WorkflowTest(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir,Path.cwd())
        os.chdir(temp.name)
        Path('src').mkdir()
        k.write(e.BRIEF,'{{brief}}')
        p=k.read(k.ROOT/'templates/plan-template.md')
        self.p=json.loads(re.search(r'(?ms)^\{\n.*?^\}',p).group())
        self.meta={'streams':[{'codec_type':'video','width':1080,'height':1920,'codec_name':'h264',
                     'duration':'15','avg_frame_rate':'30/1','pix_fmt':'yuv420p'},
                     {'codec_type':'audio','codec_name':'aac','sample_rate':'48000'},
                     {'codec_type':'subtitle'}]}
        prober=patch.object(k,'probe',return_value=self.meta)
        prober.start(); self.addCleanup(prober.stop)

    def done(self,i,v=None):
        k.finish(k.history(),i,'checked',v)

    def init(self):
        k.write(k.DOCS[0],'# Rules\nKeep every spoken number.')
        self.done(0)
        k.write(e.BRIEF,'Greeting and introduction')
        k.approve(k.history())
        k.write('src/lead.mp4','mock media')
        k.write(k.DOCS[1],'| S01 | Greeting |\n| S02 | Start |')
        self.done(1)

    def prepare(self):
        self.init()
        k.save(k.DOCS[2],dict(unit='seconds',sources=[dict(src='lead.mp4',status='speech',
            segments=[dict(start=2,end=4,text='Greeting')])]))
        self.done(2)
        k.write(k.DOCS[3],'# Plan\n~~~json\n'+json.dumps(self.p)+'\n~~~\n')
        self.done(3)
        k.tasks(k.plan(),False)
        self.done(4)

    def test_wait_and_resume(self):
        self.assertEqual(k.next_step(k.history()),0)
        k.write(k.DOCS[0],'Rules')
        self.done(0)
        self.assertEqual(k.next_step(k.history()),-1)
        with self.assertRaises(ValueError): self.done(1)
        with self.assertRaises(ValueError): k.approve(k.history())
        k.write(k.DOCS[0],'Edited rules')
        k.write(e.BRIEF,'User script')
        k.approve(k.history())
        self.assertEqual(k.next_step(k.history()),1)
        with self.assertRaises(ValueError): self.done(2)

    def test_timing_and_validation(self):
        self.prepare()
        n,subs=k.compile_plan(k.plan())
        self.assertEqual(n,210)
        self.assertIn('00:00:03,500 --> 00:00:06,333',subs)
        for key,value in [('frames',30),('id','S99'),('src','../other.mp4'),('inFrame',450)]:
            p=k.plan();p['clips'][1][key]=value
            with self.assertRaises(ValueError): k.compile_plan(p)
        k.write(k.DOCS[3],k.read(k.DOCS[3])*2)
        with self.assertRaises(ValueError): k.plan()

    def test_invalidation(self):
        self.prepare()
        self.assertEqual(k.next_step(k.history()),5)
        for i in (4,3,2,1,0):
            k.write(k.DOCS[i],'changed')
            self.assertEqual(k.next_step(k.history()),i if i else -1)

    def test_media_and_brief(self):
        self.prepare()
        k.write('src/b.png','mock')
        self.assertEqual(k.next_step(k.history()),1)
        k.write(e.BRIEF,'changed')
        self.assertEqual(k.next_step(k.history()),-1)

    def test_multi_source_single_transcript(self):
        k.write('src/other.mp4','second')
        self.init()
        def whisper(args,**kwargs):
            d=Path(args[args.index('--output_dir')+1])
            k.save(d/(Path(args[1]).stem+'.json'),{'segments':[dict(start=0,end=1,text='Hi')]})
        with patch.object(k.subprocess,'run',side_effect=whisper):
            k.transcribe('small','vi',False)
        self.done(2)
        self.assertEqual(len(k.load(k.DOCS[2])['sources']),2)
        self.assertEqual(set(Path('script').iterdir()),{e.BRIEF,*k.DOCS[:3]})

    def test_no_audio(self):
        self.init()
        self.meta['streams']=self.meta['streams'][:1]
        with patch.object(k.subprocess,'run') as invoked:
            k.transcribe('small','vi',False)
            invoked.assert_not_called()
        self.assertEqual(k.load(k.DOCS[2])['sources'][0]['status'],'no-audio')

    def test_seven_steps_mock_media(self):
        self.prepare()
        def simulate(cmd,**kwargs):
            if 'render' in cmd:
                Path(cmd[4]).write_bytes(b'mock')
            elif cmd[-1]!='-':
                Path(cmd[-1]).write_bytes(b'mock final')
            return k.subprocess.CompletedProcess(cmd,0)
        v='v01'
        with patch.object(k,'REMOTION',k.ROOT/'kit.py'),patch.object(k.subprocess,'run',side_effect=simulate):
            k.render(k.plan(),v)
            video=k.artifact(5,v)
            self.assertEqual(list(video.parent.iterdir()),[video])
            with self.assertRaises(ValueError): k.render(k.plan(),v)
            self.done(5,v)
            output_meta=json.loads(json.dumps(self.meta))
            output_meta['streams'][0]['duration']='7'
            k.probe.side_effect=lambda path: output_meta if path==video else self.meta
            k.report(v)
            f=k.artifact(6,v)
            self.assertEqual(set(f.parent.iterdir()),{f,video})
            with self.assertRaises(ValueError):self.done(6)
            k.write(f,k.read(f).replace('RESULT: PENDING','RESULT: PASS'))
            with self.assertRaises(ValueError):self.done(6)
            k.write(f,k.read(f).replace('— | PENDING | —','0-3s | PASS | checked'))
            self.done(6)
            self.assertEqual(k.next_step(k.history()),7)
            k.write(video,'changed')
            self.assertEqual(k.next_step(k.history()),5)

    def test_files_and_links(self):
        for name in k.STEPS:
            for part in ('templates/commands/'+name+'.md','skills/'+name+'.md',
                         '.agents/skills/'+name+'/SKILL.md'):
                self.assertTrue((k.ROOT/part).is_file())
            self.assertIn('skills/'+name+'.md',k.read(k.ROOT/'templates/commands'/(name+'.md')))
        self.assertEqual(len(k.STEPS),7)

