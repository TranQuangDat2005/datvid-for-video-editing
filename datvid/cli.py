"""CLI for bootstrapping and driving a DatVid project."""
import argparse
import json
import os
from pathlib import Path
import sys
import subprocess
from . import __version__
from .setup import choose, ensure_tools, MODELLIST

SEED = Path(__file__).with_name("project")
CONFIG = Path(".datvid/config.json")
AGENTS = ("codex", "claude", "gemini")
SKILLS = ("constitution-build", "timeline-specify", "video-plan", "edit-task-split")

def init(path, agent, install_tools, model, non_interactive=False):
    root=Path(path).expanduser().resolve()
    if root.exists() and not root.is_dir():
        raise ValueError(f"Not a directory: {root}")
    interactive = sys.stdin.isatty() and not (install_tools or non_interactive)
    if interactive and sys.stdout.isatty():
        from .console import banner
        banner()
    agent = agent or choose('AI agent', AGENTS, 'codex', interactive)
    model = model or choose('Whisper model', MODELLIST, 'small', interactive)
    files={}
    for f in sorted(SEED.rglob("*")):
        if f.is_file() and "__pycache__" not in f.parts and f.suffix!=".pyc":
            files[f.relative_to(SEED)]=f.read_bytes()
    if Path("kit.py") not in files or Path("workflows/runner.py") not in files:
        raise ValueError("Distribution is incomplete")
    files[CONFIG]=(json.dumps({"format":3,"agent":agent,"routes":{},"timeout":600,"whisper_model":model,
                             "language":"vi"},indent=2)+"\n").encode()
    create=[]
    issues=[]
    for rel,b in files.items():
        dst=root/rel
        if any(p.is_symlink() or (p.exists() and not p.is_dir()) or p.resolve()!=p
               for p in dst.parents if p.is_relative_to(root)) or dst.is_symlink():
            issues.append(str(rel));continue
        if not dst.exists():
            create.append((dst,b))
        elif not dst.is_file() or (dst.read_bytes()!=b and rel!=Path(".gitignore")):
            issues.append(str(rel))
    if issues:
        raise ValueError("No changes. Conflicting files: "+", ".join(issues)+
                         ". Use a new folder. For an existing DatVid project use datvid status.")
    ensure_tools(root, agent, model, install_tools, non_interactive)
    for dst,b in create:
        dst.parent.mkdir(parents=True,exist_ok=True)
        with dst.open("xb") as out: out.write(b)
    print(f"DatVid {__version__} | {root} | {agent} | added {len(create)} files",flush=True)
    if root!=Path.cwd().resolve():
        print(f'Project folder: "{root}"',flush=True)
    print(f"Sign in if needed: datvid agent login {agent}")
    print('Next: datvid run --prompt "Describe your video rules"',flush=True)
    return 0

def launch(root,args):
    # Execute the project-local engine in a fresh Python interpreter.
    env=dict(os.environ,PYTHONUTF8="1",PYTHONDONTWRITEBYTECODE="1")
    return subprocess.call([sys.executable,"-B","kit.py",*args],cwd=root,env=env)

def dispatch(args):
    if args and args[0]=="init":
        ap=argparse.ArgumentParser(prog="datvid init",description="Initialize a video project. Existing files are protected.",
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog='Examples:\n  datvid init .\n  datvid init my-video\n  datvid init "Workshop Phú Quý" --ai claude\n  datvid init D:/Videos/Recap --ai codex --install-tools')
        ap.add_argument("directory",metavar="PROJECT",nargs="?",default=".",help="Name, path, or . for the current directory")
        ap.add_argument("--ai","--agent",choices=AGENTS,help="AI CLI (default: codex)")
        ap.add_argument("--install-tools","--yes","-y",action="store_true",help="Approve installation of all missing requirements")
        ap.add_argument("--non-interactive",action="store_true",help="Never prompt. Fail if tools are missing unless --install-tools is set.")
        ap.add_argument("--model",choices=MODELLIST,
                        help="Local Whisper model")
        opts=ap.parse_args(args[1:])
        return init(opts.directory,opts.ai,opts.install_tools,opts.model,opts.non_interactive)
    if args and args[0] in ("--version","-V"):
        print(__version__);return 0
    if not args or args[0] in ("--help","-h"):
        if not args and sys.stdout.isatty():
            from .console import banner
            banner()
        print("""DatVid | Video workflows for AI CLIs

datvid init PROJECT [--ai codex|claude|gemini] [--model MODEL] [--install-tools] [--non-interactive]
datvid tools install [--only node ffmpeg whisper remotion agent] [--dry-run]
datvid doctor
datvid agent list | login NAME | set NAME [--step SKILL]
datvid run --prompt "Project rules" [--ai NAME] [--dry-run] [--step]
datvid resume [--approve] [--ai NAME] [--step]
datvid status | reset N | check | verify | done 6 "review evidence"
datvid test

Init checks required tools and asks before installing. Sign in before running AI steps.
Use only trusted projects. Run and resume send project text to the configured agent.""")
        return 0
    root=Path.cwd().resolve()
    if not (root/CONFIG).is_file() or not (root/'kit.py').is_file():
        raise ValueError("Open your project root first or run datvid init .")
    return launch(root,args)

def main():
    for stream in (sys.stdout,sys.stderr):
        if hasattr(stream,'reconfigure'):stream.reconfigure(encoding='utf-8')
    try:
        return dispatch(sys.argv[1:])
    except (OSError,ValueError) as exc:
        print(f"datvid: {exc}",file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        print("datvid: Cancelled.",file=sys.stderr)
        return 130
