"""Build-independent install and smoke test with uv. No model or agent service needed."""
import json, sys, subprocess, tempfile, tomllib, os
from pathlib import Path
from shutil import which
root=Path(__file__).resolve().parents[1]
p=tomllib.loads((root/'pyproject.toml').read_text(encoding='utf8'))['project']
wheel=root/'dist'/f"datvid-{p['version']}-py3-none-any.whl"
uv=which('uv')
if not uv:raise SystemExit('uv is required for this test')
def call(*args,at):
    subprocess.run([str(a) for a in args],cwd=at,check=True)
with tempfile.TemporaryDirectory() as temp:
    home=Path(temp).resolve()
    call(uv,'venv','--python',sys.executable,home/'env',at=home)
    bin=home/'env'/('Scripts' if os.name=='nt' else 'bin')
    py=bin/('python.exe' if os.name=='nt' else 'python')
    dv=bin/('datvid.exe' if os.name=='nt' else 'datvid')
    call(uv,'pip','install','--python',py,'--no-index',wheel,at=home)
    d=home/'Workshop Phú Quý'
    call(dv,'--version',at=home)
    probe=subprocess.run([dv,'init',d.name,'--non-interactive'],cwd=home,capture_output=True,encoding='utf8')
    if probe.returncode!=1 or 'Required tools missing' not in probe.stderr or d.exists():
        raise RuntimeError('Init should stop before writing files when Remotion is missing. '+probe.stderr)
    if '--render' not in sys.argv:
        print('Verified CLI and dependency gate')
        sys.exit(0)
    call(dv,'init',d.name,'--model','tiny','--install-tools',at=home)
    def run(*args):call(dv,*args,at=d)
    run('status')
    run('test')
    run('agent','set','gemini','--step','video-plan')
    run('run','--dry-run')
    run('tools','install','--dry-run')
    if '--render' in sys.argv:
        run('doctor')
        def put(name,text):(d/'script'/name).write_text(text,encoding='utf8')
        put('constitution.md','# Rules\nSilent test video')
        run('done','0','fixture')
        put('overal-script.md','# Story\nOne title card')
        run('approve')
        # A small generated data fixture for the renderer.
        import zlib,struct
        def chunk(key,data):
            return struct.pack('>I',len(data))+key+data+struct.pack('>I',zlib.crc32(key+data))
        (d/'src/tile.png').write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',8,8,8,2,0,0,0))+
            chunk(b'IDAT',zlib.compress((b'\0'+b'\x18\x34\x56'*8)*8))+chunk(b'IEND',b''))
        put('timeline-spec.md','| S01 | Title |')
        run('done','1','fixture')
        run('resume','--step')
        plan=dict(width=320,height=240,fps=24,fit='cover',font='Arial',fontSize=18,bottom=14,
            color='white',background='black',crf=23,sampleRate=48000,audio=False,
            clips=[dict(id='S01',inFrame=0,frames=24,src='tile.png',volume=0,title='DatVid',captions=[])])
        put('plan.md','# Plan\n~~~json\n'+json.dumps(plan)+'\n~~~')
        run('done','3','fixture')
        run('tasks')
        run('done','4','fixture')
        run('resume')
        run('verify')
        if not (d/'output/v01/video.mp4').is_file():raise RuntimeError('No render')
