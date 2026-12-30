"""Offline contract tests, using actual child processes and fake agent CLIs."""
from pathlib import Path
import tempfile, sys, subprocess, os, json, unittest, re
ROOT=Path(__file__).resolve().parents[1]
FAKE=r'''
import sys,os,json
from pathlib import Path
text=sys.stdin.buffer.read().decode('utf8')
name=sys.argv[1]
with open(os.environ['REC'],'a',encoding='utf8') as f:f.write(name+'\n')
if os.getenv('BOOM'):sys.exit(9)
if os.getenv('BAD'):print('unstructured');sys.exit(0)
if name=='claude':assert '-p' in sys.argv
if name=='codex':assert 'exec' in sys.argv
if name=='gemini':assert '--output-format' in sys.argv
assert 'DatVidQA' in text
step=text.split('bước ')[1].split('.')[0]
if step=='constitution-build':data='# Rules DatVidQA\nC01 user policy.'
elif step=='timeline-specify':data='# Timeline\n| S01 | Opening |'
elif step=='video-plan':
 data='# Plan\n~~~json\n'+json.dumps({'width':1080,'height':1920,'fps':30,'fit':'contain','font':'Arial','fontSize':56,'bottom':230,'color':'white','background':'black','crf':18,'sampleRate':48000,'audio':False,'clips':[{'id':'S01','src':'clip.png','inFrame':0,'frames':60,'volume':0,'title':'Hi','captions':[]}]})+'\n~~~'
elif step=='edit-task-split':data='# Tasks\n- [ ] S01 frame'
else:raise RuntimeError(step)
sys.stdout.buffer.write((json.dumps({'response':data}) if name=='gemini' else data).encode())
'''

class TestCLI(unittest.TestCase):
    def setUp(self):
        x=tempfile.TemporaryDirectory()
        self.addCleanup(x.cleanup)
        self.base=Path(x.name)
        self.home=self.base/'My Project'
        self.home.mkdir()
        self.rec=self.base/'log'
        self.env=dict(os.environ,PYTHONPATH=str(ROOT),PYTHONDONTWRITEBYTECODE='1',
                      PYTHONUTF8='1',REC=str(self.rec),PATH=str(self.base)+os.pathsep+os.environ['PATH'])
        stub=self.base/'mock.py'
        stub.write_text(FAKE,encoding='utf8')
        for name in ('codex','claude','gemini'):
            if os.name=='nt':
                (self.base/(name+'.cmd')).write_text(f'@echo off\n"{sys.executable}" "{stub}" {name} %*\n',encoding='utf8')
            else:
                f=self.base/name
                f.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{stub}" {name} "$@"\n')
                f.chmod(0o755)
    def go(self,*args,ok=True):
        # Test routing independently of network provisioning. The setup suite exercises the real gate.
        cmd=['-m','datvid']
        if args[0]=='init':
            args=(*args,'--non-interactive')
            cmd=['-c', 'from unittest.mock import patch; from datvid.cli import main; '
                 'patch("datvid.setup.tools.inspect_tools",return_value=[]).start(); raise SystemExit(main())']
        p=subprocess.run([sys.executable,'-B',*cmd,*args],cwd=self.home,stdin=subprocess.DEVNULL,
            env=self.env,capture_output=True,encoding='utf8',errors='replace',timeout=40)
        self.assertEqual(p.returncode==0,ok,(args,p.stdout,p.stderr))
        return p.stdout+p.stderr
    def test_conflict(self):
        f=self.home/'AGENTS.md';f.write_text('Keep')
        self.go('init','.',ok=False)
        self.assertEqual(f.read_text(),'Keep')
        self.assertFalse((self.home/'kit.py').exists())
    def test_preview(self):
        self.go('init','.', '--ai','claude')
        self.go('init','.', '--ai','claude')
        self.assertIn('claude',self.go('run','--dry-run'))
        for name in ('Node','FFprobe','Whisper'.lower(),'Remotion','@anthropic-ai/claude-code'):
            self.assertIn(name,self.go('tools','install','--dry-run'))
        self.assertFalse(self.rec.exists())
        self.assertFalse((self.home/'.datvid/tools').exists())
    def test_failure(self):
        self.go('init','.')
        for flag in ('BOOM','BAD'):
            self.env[flag]='1'
            self.go('run','--prompt','DatVidQA',ok=False)
            del self.env[flag]
            self.assertFalse((self.home/'script/constitution.md').exists())
            self.assertIn('NEXT 0',self.go('status'))
    def test_agent_chain(self):
        self.go('init','.')
        self.go('agent','set','claude','--step','timeline-specify')
        self.go('agent','set','gemini','--step','video-plan')
        self.assertIn('WAIT_USER',self.go('run','--prompt','DatVidQA "quotes" & | > %TEMP%'))
        self.assertIn('WAIT_USER',self.go('resume'))
        self.go('resume','--approve',ok=False)
        (self.home/'script/overal-script.md').write_text('DatVidQA')
        (self.home/'src/clip.png').write_bytes(b'stub')
        self.go('resume','--approve','--step')
        self.go('resume','--step')
        self.go('resume','--step')
        self.go('resume','--step')
        self.assertEqual(self.rec.read_text().splitlines(),['codex','claude','gemini','codex'])
        self.assertIn('NEXT 5',self.go('status'))
        self.assertEqual(len(list((self.home/'script').iterdir())),6)
        self.go('reset','3')
        self.go('resume','--step',ok=False)
        self.go('resume','--step','--replace','--ai','claude')
        self.assertEqual(self.rec.read_text().splitlines()[-1],'claude')
        self.assertIn('NEXT 4',self.go('status'))
    def test_seed(self):
        self.go('init','.')
        self.assertIn('Ran 8 tests',self.go('test'))

if __name__=='__main__':unittest.main()
