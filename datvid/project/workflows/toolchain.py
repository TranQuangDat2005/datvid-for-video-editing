"""Portable project tools. Nothing is installed system-wide."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import tarfile
from .platforms import target, node_release, unpack_node, install_ffmpeg_posix
import re
import shutil
import subprocess as sp
import sys
import tempfile
import time
import urllib.request
import zipfile
from .engine import load, require, save
from .progress import Progress

CONFIG = Path('.datvid/config.json')
TOOLS = Path('.datvid/tools')
NODE = TOOLS/'node'
FF = TOOLS/'ffmpeg'
WHISPER = TOOLS/'speech'
WBIN = WHISPER/('Scripts' if os.name=='nt' else 'bin')
WENV = WBIN/('python.exe' if os.name=='nt' else 'python')
MODELS = TOOLS/'models'
AGENTS = {'codex':'@openai/codex','claude':'@anthropic-ai/claude-code','gemini':'@google/gemini-cli'}
AI_STEPS = ('constitution-build','timeline-specify','video-plan','edit-task-split')
MODELLIST = ('tiny','base','small','medium','large','turbo')
PACK = ('node','ffmpeg','whisper','remotion','agent')
RCLI=Path('node_modules/.bin')/('remotion.cmd' if os.name=='nt' else 'remotion')

def configure():
    paths=[NODE if os.name=='nt' else NODE/'bin',FF,WBIN]+[TOOLS/a/'node_modules/.bin' for a in AGENTS]
    os.environ['PATH']=os.pathsep.join([str(p.resolve()) for p in paths if p.is_dir()]+[os.environ.get('PATH','')])
    os.environ['PYTHONUTF8']='1'
    os.environ['NO_COLOR']='1'
    if os.name=='nt':
        os.environ["NoDefaultCurrentDirectoryInExePath"]="1"

def config():
    d=load(CONFIG)
    require(d['format']==3 and d['agent'] in AGENTS and isinstance(d['routes'],dict),'Invalid configuration')
    require(all(k in AI_STEPS and v in AGENTS for k,v in d['routes'].items()),'Invalid agent routes')
    require(d['whisper_model'] in MODELLIST and 1<=d['timeout']<=7200,'Check timeout and model')
    return d

def which(name):
    return shutil.which(name)

def checked(args,**kw):
    sp.run([str(a) for a in args],check=True,**kw)

PROGRESS = Path(__file__).resolve().with_name('progress.py')
NODE_PROGRESS = PROGRESS.with_name('progress.cjs')


def node_install(args, npm=False):
    env = os.environ.copy()
    if npm:
        env['NODE_OPTIONS'] = (env.get('NODE_OPTIONS', '') +
                               f' --require="{NODE_PROGRESS.as_posix()}"').strip()
        print('Installing npm packages (progress per download)...', flush=True)
    bar = None
    with sp.Popen(list(map(str, args)), env=env, stdout=sp.PIPE, stderr=sp.STDOUT,
                  encoding='utf8', errors='replace') as proc:
        try:
            for line in proc.stdout:
                if not line.startswith('@datvid '):
                    if bar:
                        bar.close(False)
                        bar = None
                    print(line, end='', flush=True)
                    continue
                name, received, total, done, elapsed = json.loads(line[8:])
                if not bar or name != bar.label or received < bar.received:
                    if bar:
                        bar.close(False, newline=not npm)
                    bar = Progress(total, name)
                now = time.monotonic()
                bar.start = now - elapsed / 1000
                bar.received = received
                if done:
                    bar.close(newline=not npm)
                    if not npm:
                        bar = None
                elif bar.live or now - bar.last >= 10:
                    bar.show(now)
                    bar.last = now
        except BaseException:
            proc.kill()
            raise
        finally:
            if bar:
                bar.close(False)
        if proc.wait():
            raise sp.CalledProcessError(proc.returncode, args)


def ensure_chrome():
    print('Checking Chrome Headless Shell...', flush=True)
    node = which('node')
    if os.name != 'nt':
        node_install([node, NODE_PROGRESS])
        return
    # Remotion 4.0.320 can exit during ZIP extraction on Windows with Node 26.
    # Use its exact revision and cache location, staging the full ZIP before publish.
    info = json.loads(sp.check_output([node, str(NODE_PROGRESS), 'revision'], encoding='utf8'))
    dest = Path(info['folderPath'])
    exe = Path(info['executablePath'])
    root = Path.cwd() / 'node_modules' / '.remotion'
    require(dest.resolve() == dest and dest.parent == root / 'chrome-headless-shell'
            and exe.is_relative_to(dest) and exe.resolve() == exe, 'Unexpected Chrome path')
    if not exe.is_file():
        require(not dest.exists(), f'Incomplete Chrome installation: inspect {dest} before retrying')
        require(info['url'].startswith('https://storage.googleapis.com/chrome-for-testing-public/'),
                'Unexpected Chrome download source')
        dest.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            archive = Path(tmp) / 'chrome.zip'
            bundle = Path(tmp) / 'browser'
            download(info['url'], archive)
            print('Extracting Chrome Headless Shell...', flush=True)
            with zipfile.ZipFile(archive) as z:
                for member in z.infolist():
                    require(all(p not in ('.', '..', '') and ':' not in p and '\\' not in p
                                for p in member.filename.rstrip('/').split('/')), 'Unsafe Chrome path')
                z.extractall(bundle)
            require((bundle / exe.relative_to(dest)).is_file(), 'Missing Chrome executable')
            bundle.rename(dest)
    checked([exe, '--version'], timeout=30)


def transfer(res, out):
    length = res.headers.get('Content-Length', '')
    total = int(length) if length.isdecimal() else None
    with Progress(total, clock=time.monotonic) as bar:
        read = getattr(res, 'read1', res.read)
        while chunk := read(128 * 1024):
            out.write(chunk)
            bar.update(len(chunk))
        require(total is None or bar.received == total,
                f'Incomplete download: received {bar.received} bytes, expected {total}')


def download(url,dest):
    print('GET',url,flush=True)
    with urllib.request.urlopen(url,timeout=60) as res,dest.open('wb') as out:
        require(res.geturl().startswith('https://'),'Expected HTTPS')
        transfer(res, out)

def portable(name):
    system,arch=target()
    TOOLS.mkdir(parents=True,exist_ok=True)
    if name=='ffmpeg' and system!='win':
        install_ffmpeg_posix(TOOLS,FF,system,arch,checked)
        configure()
        return
    with tempfile.TemporaryDirectory(dir=TOOLS) as d:
        d=Path(d); manifest=d/'sha.txt'; archive=d/'tool.zip'
        if name=='node':
            base='https://nodejs.org/dist/latest-v22.x/'
            download(base+'SHASUMS256.txt',manifest)
            expected,filename=node_release(manifest.read_text(encoding='utf8'),system,arch)
            url=base+filename
            dest=NODE
        else:
            url='https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip'
            download(url+'.sha256',manifest)
            expected=manifest.read_text(encoding='utf-8-sig').split()[0]
            dest=FF
        download(url,archive)
        print('Verifying SHA-256...', flush=True)
        with archive.open('rb') as inp:
            require(hashlib.file_digest(inp,'sha256').hexdigest()==expected.lower(),'Checksum failed '+name)
        print('Extracting', name, '...', flush=True)
        bundle=d/'bundle'
        bundle.mkdir()
        if name=='node' and system!='win':
            unpack_node(archive,bundle,filename)
            require(not dest.exists(),f'Inspect existing {dest} before replacing')
            bundle.rename(dest)
            configure()
            return
        with zipfile.ZipFile(archive) as z:
            for m in z.infolist():
                if m.is_dir():continue
                parts=m.filename.split('/')
                if name=='node':
                    if parts[0]!=filename[:-4]:continue
                    parts=parts[1:]
                elif parts[-1] in ('ffmpeg.exe','ffprobe.exe','LICENSE','LICENSE.txt'):
                    parts=[parts[-1]]
                else:
                    continue
                require(parts and all(x not in ('','.','..') and ':' not in x and '\\' not in x for x in parts),
                        'Unsafe archive path')
                f=bundle.joinpath(*parts)
                f.parent.mkdir(parents=True,exist_ok=True)
                with z.open(m) as inp,f.open('xb') as out:
                    shutil.copyfileobj(inp,out)
        needed=['node.exe','npm.cmd'] if name=='node' else ['ffmpeg.exe','ffprobe.exe']
        require(all((bundle/n).is_file() for n in needed),'Incomplete archive')
        require(not dest.exists(),f'Inspect existing {dest} before replacing')
        bundle.rename(dest)
    configure()

def _check_node():
    if not (which('node') and which('npm')):return False
    return int(sp.check_output([which('node'),'-p','process.versions.node.split(".")[0]'],
               text=True,timeout=15).strip())>=22

def runs(exe, *args):
    if not exe:
        return False
    try:
        return sp.run([str(exe), *args], timeout=45, stdin=sp.DEVNULL,
                      stdout=sp.DEVNULL, stderr=sp.DEVNULL).returncode == 0
    except (OSError, sp.SubprocessError):
        return False

def node_ok():
    try:
        return _check_node() and runs(which('npm'), '--version')
    except (OSError, ValueError, sp.SubprocessError):
        return False

def ffmpeg_ok():
    return all(runs(which(name), '-version') for name in ('ffmpeg', 'ffprobe'))

def model_file(model):
    return {'large': 'large-v3', 'turbo': 'large-v3-turbo'}.get(model, model) + '.pt'

def model_directory(model):
    cache = Path(os.getenv('XDG_CACHE_HOME') or Path.home()/'.cache')/'whisper'
    for folder in (MODELS, cache):
        f = folder / model_file(model)
        if f.is_file() and f.stat().st_size > 0:
            return folder.resolve()
    return MODELS.resolve()

def remotion_ready():
    if not RCLI.is_file():
        return False
    try:
        packages = load(Path('package.json'))['dependencies']
        for pkg, version in packages.items():
            if load(Path('node_modules')/pkg/'package.json')['version'] != version:
                return False
    except (KeyError, ValueError, OSError, TypeError):
        return False
    names = {'chrome-headless-shell','headless_shell','chrome-headless-shell.exe','headless_shell.exe'}
    return any(f.name in names and f.is_file() and f.stat().st_size > 0
               for f in Path('node_modules/.remotion').rglob('*'))

def inspect_tools(agent, model):
    print('Checking required tools...', flush=True)
    missing = []
    checks = (
        ('node', 'Node.js 22+ and npm', node_ok),
        ('ffmpeg', 'FFmpeg and FFprobe', ffmpeg_ok),
        ('whisper', 'Whisper and model ' + model,
         lambda: runs(which('whisper'), '--help') and (model_directory(model)/model_file(model)).is_file()
                 and (model_directory(model)/model_file(model)).stat().st_size > 0),
        ('remotion', 'Remotion, React and Chrome Headless Shell', remotion_ready),
        ('agent', agent + ' CLI', lambda: runs(which(agent), '--version')),
    )
    for name, label, test in checks:
        ok = test()
        print(('  OK       ' if ok else '  MISSING  ') + label, flush=True)
        if not ok:
            missing.append(name)
    return missing

def install_component(name,cfg,agents,model,skip_model):
    if name=='node':
        if not node_ok():portable(name)
        require(node_ok(),'Need Node >=22 with npm')
        checked([which('node'),'--version'])
    elif name=='ffmpeg':
        if not ffmpeg_ok(): portable(name)
        for f in ('ffmpeg','ffprobe'): checked([which(f),'-version'],stdout=sp.DEVNULL)
    elif name=='whisper':
        if not WENV.is_file():
            checked([sys.executable,'-m','venv',WHISPER])
        configure()
        if not (WBIN/('whisper.exe' if os.name=='nt' else 'whisper')).is_file():
            checked([WENV.resolve(),PROGRESS,'pip'])
        configure()
        checked([WENV.resolve(),'-c','import whisper; print(whisper.__version__)'])
        if not skip_model:
            print('Loading Whisper model', model, '(downloading if needed)...', flush=True)
            checked([WENV.resolve(),PROGRESS,
                     model,model_directory(model)])
        if cfg is not None:
            cfg['whisper_model']=model
            save(CONFIG,cfg)
    elif name=='remotion':
        node_install([which('npm'),'install','--no-progress','--no-audit','--no-fund'], npm=True)
        ensure_chrome()
    elif name=='agent':
        for a in agents:
            if not runs(which(a),'--version'):
                prefix=TOOLS/a
                prefix.mkdir(parents=True,exist_ok=True)
                node_install([which('npm'),'install','--no-progress','--prefix',prefix,'--no-audit','--no-fund',AGENTS[a]], npm=True)
                configure()
            require(which(a),a+' not found after installation')
            checked([which(a),'--version'])
            if cfg is not None:print('To authenticate: datvid agent login '+a)

def install(args):
    ap=argparse.ArgumentParser(prog='datvid tools')
    ap.add_argument('operation',choices=['install'])
    ap.add_argument('--only',nargs='+',choices=PACK,default=PACK)
    ap.add_argument('--ai',choices=AGENTS)
    ap.add_argument('--model',choices=MODELLIST)
    ap.add_argument('--skip-model',action='store_true')
    ap.add_argument('--dry-run',action='store_true')
    opt=ap.parse_args(args);cfg=config()
    agents=[opt.ai] if opt.ai else sorted({cfg['agent'],*cfg['routes'].values()})
    model=opt.model or cfg['whisper_model']
    parts=set(opt.only)
    if parts & {'remotion','agent'}:parts.add('node')
    if 'whisper' in parts:parts.add('ffmpeg')
    if 'ffmpeg' in parts and os.name!='nt' and not (which('ffmpeg') and which('ffprobe')):
        parts.add('node')
    print('Platform',platform.system(),platform.machine())
    failed=[]
    for name in PACK:
        if name not in parts:continue
        detail={'agent':', '.join(AGENTS[x] for x in agents),'node':'Node >=22 + npm',
                'whisper':'openai-whisper '+('(no weights)' if opt.skip_model else model),
                'remotion':'Remotion + React + browser','ffmpeg':'FFmpeg + FFprobe'}
        print('PLAN' if opt.dry_run else 'CHECK',name,detail[name],flush=True)
        if opt.dry_run:continue
        if 'node' in failed and name in ('remotion','agent'):
            print('SKIP',name,'requires Node + npm');failed.append(name);continue
        try:
            install_component(name,cfg,agents,model,opt.skip_model)
        except (OSError,ValueError,sp.SubprocessError,zipfile.BadZipFile,tarfile.TarError) as exc:
            print('FAILED',name,str(exc),file=sys.stderr);failed.append(name)
    require(not failed,'Retry: datvid tools install --only '+' '.join(failed))
    if not opt.dry_run:print('Tool checks complete. Use datvid doctor.')

def agent_cli(args):
    ap=argparse.ArgumentParser(prog="datvid agent")
    actions=ap.add_subparsers(dest='operation',required=True)
    actions.add_parser("list")
    for act in ('login','set'):
        a=actions.add_parser(act)
        a.add_argument('name',choices=AGENTS)
        if act=='set':a.add_argument('--step',choices=AI_STEPS)
    a=ap.parse_args(args)
    cfg=config()
    if a.operation=='list':
        for name in AGENTS:print(name,which(name) or 'MISSING')
        print('Default:',cfg['agent'])
        for step in AI_STEPS:print(step,'->',cfg['routes'].get(step,cfg['agent']))
    elif a.operation=='set':
        if a.step: cfg['routes'][a.step]=a.name
        else: cfg['agent']=a.name
        save(CONFIG,cfg)
        print(a.step or 'default','->',a.name)
    else:
        exe=which(a.name)
        require(exe,'Run datvid tools install --only agent --ai '+a.name)
        with tempfile.TemporaryDirectory() as d:
            checked([exe,*{'codex':['login'],'claude':['auth','login'],'gemini':[]}[a.name]],cwd=d)
