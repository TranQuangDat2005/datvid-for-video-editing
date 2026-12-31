"""Terminal menus for init, with no runtime package dependencies."""
from contextlib import contextmanager
import os
import shutil
import sys

LOGO = """\
██████╗  █████╗ ████████╗██╗   ██╗██╗ ██████╗
██╔══██╗██╔══██╗╚══██╔══╝██║   ██║██║ ██╔══██╗
██║  ██║███████║   ██║   ██║   ██║██║ ██║   ██╗
██║  ██║██╔══██║   ██║   ╚██╗ ██╔╝██║ ██║  ██╔╝
██████╔╝██║  ██║   ██║    ╚████╔╝ ██║ ██████╔╝
╚═════╝ ╚═╝  ╚═╝   ╚═╝     ╚═══╝  ╚═╝ ╚═════╝"""
NAMES = {'codex': 'Codex CLI', 'claude': 'Claude Code', 'gemini': 'Gemini CLI'}


@contextmanager
def terminal():
    if os.name == 'nt':
        import ctypes
        import msvcrt
        kernel = ctypes.windll.kernel32
        handle = ctypes.c_void_p(msvcrt.get_osfhandle(sys.stdout.fileno()))
        mode = ctypes.c_uint()
        if not (kernel.GetConsoleMode(handle, ctypes.byref(mode))
                and kernel.SetConsoleMode(handle, mode.value | 4)):
            yield False
            return
        try:
            yield True
        finally:
            kernel.SetConsoleMode(handle, mode.value)
    else:
        import termios
        import tty
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setcbreak(fd, termios.TCSANOW)
            yield True
        finally:
            termios.tcsetattr(fd, termios.TCSANOW, old)


def read_key():
    if os.name == 'nt':
        import msvcrt
        key = msvcrt.getwch()
        if key in ('\x00', '\xe0'):
            return {'H': 'up', 'P': 'down'}.get(msvcrt.getwch())
        return key
    import select
    fd = sys.stdin.fileno()
    key = os.read(fd, 1)
    if not key:
        raise EOFError
    if key == b'\x1b' and select.select([fd], [], [], 0.1)[0]:
        if os.read(fd, 1) in (b'[', b'O') and select.select([fd], [], [], 0.1)[0]:
            return {b'A': 'up', b'B': 'down'}.get(os.read(fd, 1))
        return None
    return key.decode('ascii', 'ignore')


def accent(text):
    return text if 'NO_COLOR' in os.environ else f'\033[1;96m{text}\033[0m'


def banner():
    width = shutil.get_terminal_size().columns - 1
    lines = LOGO.splitlines() if width >= max(map(len, LOGO.splitlines())) else ['DATVID']
    for line in lines:
        print(accent(line.ljust(max(map(len, lines))).center(width).rstrip()))
    print('DatVid by TranQuangDat2005'.center(width).rstrip(), flush=True)


def panel(label, options, index, width):
    title = f' Choose your {label} '
    rows = ['╭' + title[:width-2].center(width-2, '─') + '╮']
    for i, name in enumerate(options):
        text = name + (f' ({NAMES[name]})' if name in NAMES else '')
        line = ('  ▶  ' if i == index else '     ') + text
        line = line[:width-2].ljust(width-2)
        rows.append('│' + (accent(line) if i == index else line) + '│')
    hint = '↑/↓ Navigate   Enter Select   Esc Cancel' if width >= 44 else '↑/↓ Move  Enter OK  Esc Cancel'
    rows.append('│' + hint.center(width-2) + '│')
    rows.append('╰' + '─' * (width-2) + '╯')
    return '\n'.join(rows)


def select(label, options, default):
    size = shutil.get_terminal_size()
    if (not sys.stdout.isatty() or (os.name != 'nt' and os.getenv('TERM') == 'dumb')
            or size.columns < 34 or size.lines < len(options)+4):
        return None
    index = options.index(default)
    with terminal() as enabled:
        if not enabled:
            return None
        print('\033[?25l', end='')
        try:
            while True:
                print(panel(label, options, index, size.columns-1), end='', flush=True)
                key = read_key()
                if key in ('\x1b', '\x03'):
                    raise KeyboardInterrupt
                if key in ('\r', '\n'):
                    return options[index]
                if key in ('up', 'down'):
                    index = (index + (1 if key == 'down' else -1)) % len(options)
                elif key and key in '123456789' and int(key) <= len(options):
                    index = int(key)-1
                print(f'\r\033[{len(options)+2}A', end='')
        finally:
            print('\033[?25h', flush=True)
