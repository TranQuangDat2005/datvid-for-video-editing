"""Progress rendering shared by DatVid and the isolated Whisper environment."""
import shutil
import sys
import time


def size(n):
    for unit in ('B', 'KiB', 'MiB', 'GiB'):
        if n < 1024 or unit == 'GiB':
            return f'{n:.1f} {unit}' if unit != 'B' else f'{n} B'
        n /= 1024


class Progress:
    def __init__(self, total, label='', clock=time.monotonic):
        self.total = total
        self.label = label
        self.clock = clock
        self.start = self.last = clock()
        self.live = sys.stdout.isatty()
        self.visible = False
        self.received = 0
        if self.live:
            self.show(self.start)

    def update(self, amount):
        self.received += amount
        now = self.clock()
        if now - self.last >= (0.2 if self.live else 10):
            self.show(now)
            self.last = now

    def show(self, now, done=False):
        rate = self.received / max(now - self.start, 0.001)
        line = f'{size(self.received)}  {size(int(rate))}/s'
        bar = ''
        if self.total:
            pct = 100 if done else min(99, self.received * 100 // self.total)
            bar = '[' + ('#' * (pct // 5)).ljust(20, '-') + '] '
            line = f'{pct:3}%  {size(self.received)}/{size(self.total)}  {size(int(rate))}/s'
            if rate and not done:
                mins, secs = divmod(int(max(0, self.total-self.received) / rate), 60)
                line += f'  ETA {mins:02}:{secs:02}'
        if self.live:
            width = max(1, shutil.get_terminal_size().columns - 1)
            if len(bar + line) <= width:
                line = bar + line
            if self.label and width > len(line) + 3:
                line += '  ' + self.label
            print('\r' + line[:width].ljust(width), end='', flush=True)
            self.visible = True
        else:
            print(self.label, line, sep=' ' if self.label else '', flush=True)

    def close(self, success=True, newline=True):
        if success and (not self.total or self.received == self.total):
            self.show(self.clock(), True)
        if self.visible and newline:
            print(flush=True)
            self.visible = False

    def __enter__(self):
        return self

    def __exit__(self, exc, *_):
        self.close(exc is None)


def install_whisper():
    # Observe the stream pip already uses, preserving its cache and validation.
    from pip._internal.cli.main import main
    from pip._vendor.urllib3.response import HTTPResponse
    stream = HTTPResponse.stream

    def tracked(response, *args, **kwargs):
        chunks = stream(response, *args, **kwargs)
        length = response.headers.get('Content-Length', '')
        if (response.status != 200 or response.headers.get('Content-Encoding')
                or (length.isdecimal() and int(length) < 65536)):
            yield from chunks
            return
        with Progress(int(length) if length.isdecimal() else None, 'pip') as bar:
            for chunk in chunks:
                bar.update(len(chunk))
                yield chunk

    HTTPResponse.stream = tracked
    try:
        return main(['install', '--disable-pip-version-check', '--progress-bar', 'off', 'openai-whisper'])
    finally:
        HTTPResponse.stream = stream


def load_model(model, folder):
    import whisper
    # Keep Whisper's own URL selection, checksum validation and cache handling.
    def meter(*args, **kwargs):
        return Progress(kwargs.get('total'), 'Whisper ' + model)

    original = whisper.tqdm
    whisper.tqdm = meter
    try:
        whisper.load_model(model, device='cpu', download_root=folder)
    finally:
        whisper.tqdm = original


if __name__ == '__main__':
    if sys.argv[1] == 'pip':
        sys.exit(install_whisper())
    else:
        load_model(*sys.argv[1:])
