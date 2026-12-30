"""Inspect both distributions locally, without uploading or extracting code."""
from pathlib import Path
import zipfile
import tarfile
import tomllib
import email
import hashlib
import csv
import io
import base64

root=Path(__file__).resolve().parents[1]
p=tomllib.loads((root/'pyproject.toml').read_text('utf8'))['project']
key=p['name']+'-'+p['version']
wheel=root/'dist'/(key+'-py3-none-any.whl')
sdist=root/'dist'/(key+'.tar.gz')
files={f.relative_to(root).as_posix():f.read_bytes() for f in (root/'datvid').rglob('*')
       if f.is_file() and '__pycache__' not in f.parts and not f.name.endswith('.pyc')}
def check(condition,message):
    if not condition:raise ValueError(message)
def validate(names):
    for n in names:
        parts=n.split('/')
        check(not n.startswith('/') and '..' not in parts and '\\' not in n,'Unsafe archive member')
        check(not set(parts).intersection({'.env','.datkit','.datvid','.venv','.git','node_modules','__pycache__'}),n)
        check(not n.lower().endswith(('.mp4','.mov','.pem','.key','.pyc','.pt')),n)
        for folder in ('/project/src/', '/project/output/'):
            if folder in n:
                # Wheels include directory entries alongside placeholder files.
                check(n.partition(folder)[2] in ('', '.gitkeep'),
                      'Private media or output in package: '+n)
with zipfile.ZipFile(wheel) as w:
    check(w.testzip() is None,'damaged wheel')
    names=w.namelist()
    validate(names)
    for n,b in files.items():check(w.read(n)==b,'Changed after build: '+n)
    prefix=key+'.dist-info/'
    metadata=email.message_from_bytes(w.read(prefix+'METADATA'))
    check(metadata['Name']==p['name'] and metadata['Version']==p['version'],'Metadata mismatch')
    check(b'datvid=datvid.cli:main' in w.read(prefix+'entry_points.txt').replace(b' ',b''),'Entry point missing')
    rows=csv.reader(io.StringIO(w.read(prefix+'RECORD').decode('utf8')))
    recorded=set()
    for n,d,size in rows:
        recorded.add(n)
        if n.endswith('/RECORD'):continue
        data=w.read(n)
        actual=base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip('=')
        check(d=='sha256='+actual and int(size)==len(data),'Invalid RECORD: '+n)
    check(recorded=={n for n in names if not n.endswith('/')},'RECORD mismatch')
with tarfile.open(sdist,'r:gz') as t:
    validate(m.name for m in t.getmembers() if m.isfile())
    # uv can reformat TOML arrays when building the source distribution.
    with t.extractfile(key+'/pyproject.toml') as config:
        check(tomllib.load(config)==tomllib.loads((root/'pyproject.toml').read_text('utf8')),
              'pyproject.toml configuration mismatch')
    for n in [*files,'README.md']:
        check(t.extractfile(key+'/'+n).read()==(root/n).read_bytes(),n)
print('Verified',wheel.name,sdist.name,len(files),'packaged files')
