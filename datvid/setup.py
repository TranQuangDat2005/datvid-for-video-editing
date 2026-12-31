"""Interactive setup. Ask once, then install and verify before writing a project."""
from contextlib import chdir, suppress
from pathlib import Path
import os
import subprocess
import tarfile
import zipfile

from . import console
from .project.workflows import toolchain as tools

MODELLIST = tools.MODELLIST
MANIFEST = Path(__file__).resolve().parent / 'project' / 'package.json'


def choose(label, options, default, interactive):
    if not interactive:
        return default
    selected = console.select(label, options, default)
    if selected is not None:
        return selected
    print(f'{label}: ' + '  '.join(f'{n}. {name}' for n, name in enumerate(options, 1)))
    while True:
        answer = input(f'Select {label} [{default}]: ').strip().lower()
        if not answer:
            return default
        if answer in options:
            return answer
        if answer in map(str, range(1, len(options) + 1)):
            return options[int(answer) - 1]
        print('Enter a listed name or number.')


def approve(missing, auto, non_interactive):
    if auto:
        return
    if not non_interactive:
        print('Downloads are local to this project and may require several GB.')
        try:
            answer = input('Install all missing required tools now? [y/N] ').strip().lower()
        except EOFError:
            answer = ''
        if answer in ('y', 'yes'):
            return
    raise ValueError('Initialization stopped. Required tools missing: ' + ', '.join(missing)
                     + '. Install them first or retry with --install-tools.')


def ensure_tools(root, agent, model, auto=False, non_interactive=False):
    """Do not execute a target project's kit.py during initialization."""
    env = os.environ.copy()
    new = not root.exists()
    if new:
        root.mkdir(parents=True)
    try:
        with chdir(root):
            for directory in (Path('node_modules'), tools.TOOLS):
                if directory.is_symlink() or directory.resolve() != root/directory:
                    raise ValueError(f'Use a project-local directory for {directory}.')
            tools.configure()
            missing = tools.inspect_tools(agent, model)
            if not missing:
                return
            approve(missing, auto, non_interactive)
            manifest = Path('package.json')
            staged = 'remotion' in missing and not manifest.exists()
            if staged:
                with manifest.open('xb') as stream:
                    stream.write(MANIFEST.read_bytes())
            try:
                for component in missing:
                    print('Installing', component, '...', flush=True)
                    try:
                        tools.install_component(component, None, [agent], model, False)
                    except (OSError, ValueError, subprocess.SubprocessError,
                            zipfile.BadZipFile, tarfile.TarError) as exc:
                        raise ValueError(f'Failed to install {component}. Initialization stopped. '
                                         f'Fix the problem and retry init. {exc}') from exc
                tools.configure()
                failed = tools.inspect_tools(agent, model)
                if failed:
                    raise ValueError('Initialization stopped. Verification failed: ' + ', '.join(failed))
            finally:
                if staged and manifest.is_file() and manifest.read_bytes() == MANIFEST.read_bytes():
                    manifest.unlink()
    finally:
        os.environ.clear()
        os.environ.update(env)
        if new:
            with suppress(OSError):
                root.rmdir()  # Only remove an empty directory created by this call.

