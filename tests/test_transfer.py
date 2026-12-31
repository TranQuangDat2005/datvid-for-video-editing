from io import BytesIO, StringIO
from unittest import TestCase
from unittest.mock import patch
from datvid.project.workflows import toolchain


class TransferTests(TestCase):
    def run_transfer(self, length, live=True):
        source = BytesIO(b'x' * 262144)
        source.headers = {} if length is None else {'Content-Length': str(length)}
        log = StringIO()
        log.isatty = lambda: live
        target = BytesIO()
        self.log = log
        with patch('sys.stdout', log), patch.object(toolchain.time, 'monotonic', side_effect=[0, 1, 2, 3]):
            toolchain.transfer(source, target)
        self.assertEqual(target.getvalue(), source.getvalue())
        return log.getvalue()

    def test_progress(self):
        log = self.run_transfer(262144)
        for value in ('50%', '128.0 KiB/s', 'ETA 00:01', '100%'):
            self.assertIn(value, log)

    def test_unknown_size(self):
        log = self.run_transfer(None)
        self.assertIn('256.0 KiB', log)
        self.assertNotIn('%', log)

    def test_redirect(self):
        log = self.run_transfer(262144, False)
        self.assertNotIn('\r', log)
        self.assertEqual(len(log.splitlines()), 1)

    def test_truncated(self):
        with self.assertRaisesRegex(ValueError, 'Incomplete download'):
            self.run_transfer(300000)
        self.assertNotIn('100%', self.log.getvalue())
        self.assertTrue(self.log.getvalue().endswith('\n'))

class InstallerProgressTests(TestCase):
    def test_whisper(self):
        from types import SimpleNamespace
        from datvid.project.workflows import progress
        import sys
        original = object()
        def load(model, device, download_root):
            with whisper.tqdm(total=1024, unit='iB') as bar:
                bar.update(1024)
        whisper = SimpleNamespace(tqdm=original, load_model=load)
        with patch.dict(sys.modules, whisper=whisper), patch('sys.stdout', StringIO()) as log:
            progress.load_model('large', 'models')
        self.assertIs(whisper.tqdm, original)
        self.assertIn('Whisper large 100%', log.getvalue())

    def test_npm_parallel_downloads(self):
        import sys
        output = StringIO()
        output.isatty = lambda: True
        script = """print('@datvid ["a.tgz",512,1024,false,1000]')
print('@datvid ["b.tgz",1024,2048,false,1000]')
print('@datvid ["b.tgz",2048,2048,true,2000]')
print('installed')"""
        with patch('sys.stdout', output), patch('shutil.get_terminal_size', return_value=__import__('os').terminal_size((120,24))):
            toolchain.node_install([sys.executable, '-c', script], npm=True)
        text = output.getvalue()
        for value in ('[##########----------]', '50%', 'ETA 00:01', 'b.tgz', '100%', 'installed'):
            self.assertIn(value, text)
        self.assertEqual(text.count('\n'), 3)

    def test_failed_process(self):
        import sys, subprocess
        with self.assertRaises(subprocess.CalledProcessError):
            toolchain.node_install([sys.executable, '-c', 'raise SystemExit(2)'])
