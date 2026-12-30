"""Select platform-specific Node.js and FFmpeg distributions."""
from pathlib import Path
import os
import platform
import re
import shutil
import tarfile
from .engine import require

def target(system=None,machine=None):
    name=(system or platform.system()).lower()
    machine=(machine or platform.machine()).lower()
    osname={'windows':'win','darwin':'darwin','linux':'linux'}.get(name)
    arch={'x86_64':'x64','amd64':'x64','arm64':'arm64','aarch64':'arm64'}.get(machine)
    require(osname and arch, f'Unsupported automatic downloads for {name}/{machine}. Use tools on PATH.')
    return osname,arch

def node_release(manifest,system,arch):
    ext={'win':'zip','linux':'tar.xz','darwin':'tar.gz'}[system]
    suffix=re.escape(f'-{system}-{arch}.{ext}')
    match=re.search(r'(?m)^([a-fA-F0-9]{64})[ \t]+(node-v22\.\d+\.\d+'+suffix+r')[ \t]*\r?$',manifest)
    require(match,f'No Node release for {system}/{arch}')
    return match.groups()

def unpack_node(archive,bundle,filename):
    # Extract node and npm only. Do not follow symlinks in downloaded archives.
    prefix=filename.split('.tar.')[0]+'/'
    with tarfile.open(archive,'r:*') as t:
        for m in t:
            if not m.isfile() or not m.name.startswith(prefix):
                continue
            rel=m.name[len(prefix):]
            if rel not in ('bin/node','LICENSE') and not rel.startswith('lib/node_modules/npm/'):
                continue
            parts=rel.split('/')
            require(all(x not in ('','.','..') and '\\' not in x and ':' not in x for x in parts),
                    'Invalid Node archive path')
            dst=bundle.joinpath(*parts)
            dst.parent.mkdir(exist_ok=True,parents=True)
            with t.extractfile(m) as src,dst.open('xb') as out:
                shutil.copyfileobj(src,out)
            dst.chmod(0o755 if m.mode & 0o111 else 0o644)
    require((bundle/'bin/node').is_file(),'Missing Node executable')
    (bundle/'bin/node').chmod(0o755)
    for cmd in ('npm','npx'):
        name='lib/node_modules/npm/bin/'+cmd+'-cli.js'
        require((bundle/name).is_file(),'Missing '+name)
        (bundle/name).chmod(0o755)
        (bundle/'bin'/cmd).symlink_to('../'+name)

def ff_packages(system,arch):
    require(system in ('darwin','linux') and arch in ('x64','arm64'),'Unknown npm target')
    return [f'@{name}-installer/{system}-{arch}' for name in ('ffmpeg','ffprobe')]

def install_ffmpeg_posix(tool_dir,dest,system,arch,run):
    # npm validates the tarball integrity. Extract only the two platform binaries.
    import tempfile
    pkgs=ff_packages(system,arch)
    npm=shutil.which('npm')
    require(npm,'npm is required to install FFmpeg on this system')
    with tempfile.TemporaryDirectory(dir=tool_dir) as td:
        temp=Path(td)
        (temp/'package.json').write_text('{"private":true}',encoding='utf8')
        run([npm,'install','--prefix',temp,'--no-audit','--ignore-scripts','--no-fund',*pkgs])
        staged=temp/'ready'
        staged.mkdir()
        for pkg,name in zip(pkgs,('ffmpeg','ffprobe')):
            exe=temp/'node_modules'/pkg/name
            require(exe.is_file() and not exe.is_symlink(),'Missing binary '+pkg)
            shutil.copyfile(exe,staged/name)
            (staged/name).chmod(0o755)
            run([staged/name,'-version'])
        require(not dest.exists(),'Destination already exists')
        staged.rename(dest)
