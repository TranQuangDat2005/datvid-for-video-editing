"""Persistent workflow control for DatVid. Paths are relative to the project root."""
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

S = Path('script')
SRC = Path('src')
BRIEF = S/'overal-script.md'
STATE = Path('.datvid/state.json')
STEPS = ('constitution-build','timeline-specify','voice-detect-to-text',
         'video-plan','edit-task-split','edit-video','quality-check')
DOCS = [S/name for name in ('constitution.md','timeline-spec.md','transcript.json',
                            'plan.md','edit-task.md')]
IMAGES = {'.jpg','.jpeg','.png','.webp'}
VIDEO = {'.mp4','.mov','.webm','.mkv','.m4v','.avi'}


def require(cond, msg):
    if not cond:
        raise ValueError(msg)

def read(f):
    return Path(f).read_text(encoding='utf-8-sig')

def load(f):
    return json.loads(read(f))

def write(f, data):
    f = Path(f)
    f.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', dir=f.parent, encoding='utf8', delete=False) as tmp:
        tmp.write(data)
    os.replace(tmp.name, f)

def save(f, obj):
    write(f,json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n')

def digest(f):
    if not f.is_file():
        return None
    with f.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()

def media_index():
    return {f.relative_to(SRC).as_posix():[f.stat().st_size,f.stat().st_mtime_ns]
            for f in sorted(SRC.rglob('*')) if f.is_file() and f.suffix.lower() in VIDEO|IMAGES}

def source(name):
    require(isinstance(name,str) and name and '\\' not in name and not Path(name).is_absolute()
            and '..' not in Path(name).parts and ':' not in name,'Invalid src path')
    f = SRC/name
    require(f.resolve().is_relative_to(SRC.resolve()) and f.is_file(),f'Missing source {name}')
    return f

def clean(f):
    text = re.sub(r'<!--.*?-->','',read(f),flags=re.S).strip()
    require(text and not re.search(r'\{\{[^{}\n]+\}\}',text),f'Incomplete template {f}')
    return text

def version(v):
    require(v and re.fullmatch(r'v[0-9]+',v),'Use a version such as v01')
    return Path('output')/v

def artifact(i,v=None):
    if i<5:
        return DOCS[i]
    return version(v)/('video.mp4' if i==5 else 'quality-check.md')

def history():
    return load(STATE) if STATE.exists() else {'steps':[]}

def next_step(h):
    log=h['steps']
    if not log or not DOCS[0].is_file():
        return 0
    if h.get('approval') != [digest(DOCS[0]),digest(BRIEF)] or not BRIEF.is_file():
        return -1
    if len(log)>1 and h.get('media')!=media_index():
        return 1
    for i,row in enumerate(log[1:],1):
        if digest(artifact(i,row['version']))!=row['sha256']:
            return i
        if i==5 and row.get('renderer')!=digest(Path('remotion/index.jsx')):
            return 5
    return len(log)

def status(h):
    i=next_step(h)
    if i==-1:
        print('WAIT_USER | Review script/constitution.md, fill script/overal-script.md, then datvid resume --approve.')
    elif i==7:
        print('PASS',version(h['steps'][5]['version']))
    else:
        print('NEXT',i,'templates/commands/'+STEPS[i]+'.md')
    return i

def gate(h,i):
    j=next_step(h)
    require(i==j, f'Expected step {j}. Run datvid status.')

def approve(h):
    require(h['steps'] and DOCS[0].exists(),'Finish constitution-build first')
    clean(DOCS[0]); clean(BRIEF)
    a=[digest(DOCS[0]),digest(BRIEF)]
    if h.get('approval')!=a:
        h['steps']=h['steps'][:1]
        h['steps'][0]['sha256']=a[0]
        h['approval']=a
        save(STATE,h)
    status(h)

