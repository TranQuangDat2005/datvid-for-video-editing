"""Dependency gate contract tests. No network access or actual package installs."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch, call
from contextlib import chdir, redirect_stdout
from io import StringIO

from datvid import cli, setup


class SetupTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / 'My Project'
        self.out = StringIO()
        self.enterContext(redirect_stdout(self.out))
        self.inspector = self.enterContext(patch.object(setup.tools, 'inspect_tools', return_value=['whisper']))
        self.install = self.enterContext(patch.object(setup.tools, 'install_component'))

    def init(self, *args):
        return cli.dispatch(['init', str(self.root), '--ai', 'claude', '--model', 'tiny', *args])

    def test_interactive_selection(self):
        self.inspector.return_value = []
        with patch.object(sys.stdin, 'isatty', return_value=True), patch.object(sys.stdout, 'isatty', return_value=False), patch('builtins.input', side_effect=['x','3','base']):
            self.assertEqual(cli.dispatch(['init', str(self.root)]), 0)
        self.inspector.assert_called_once_with('gemini','base')
        self.install.assert_not_called()
        cfg = json.loads((self.root/'.datvid/config.json').read_text(encoding='utf8'))
        self.assertEqual((cfg['agent'], cfg['whisper_model']), ('gemini','base'))

    def test_refusal_and_eof(self):
        for answer in (['no'], [''], EOFError()):
            with patch('builtins.input', side_effect=answer), self.assertRaisesRegex(ValueError,'Initialization stopped'):
                self.init()
            self.assertFalse(self.root.exists())
        self.install.assert_not_called()

    def test_non_interactive_never_downloads_by_default(self):
        self.root.mkdir()
        (self.root/'notes.txt').write_text('keep')
        with patch('builtins.input', side_effect=AssertionError), self.assertRaisesRegex(ValueError,'missing: whisper'):
            self.init('--non-interactive')
        self.assertEqual([p.name for p in self.root.iterdir()], ['notes.txt'])
        self.install.assert_not_called()

    def test_consent_only_missing(self):
        self.inspector.side_effect = [['ffmpeg','whisper'], []]
        with patch('builtins.input', return_value='Y') as confirm:
            self.assertEqual(self.init(), 0)
        confirm.assert_called_once()
        self.assertEqual(self.install.call_args_list, [
            call('ffmpeg',None,['claude'],'tiny',False),call('whisper',None,['claude'],'tiny',False)])
        self.assertEqual(self.inspector.call_count, 2)
        self.assertTrue((self.root/'kit.py').is_file())

    def test_auto_and_manifest(self):
        self.inspector.side_effect = [['remotion'], []]
        def install(*args):
            self.assertEqual(Path('package.json').read_bytes(), setup.MANIFEST.read_bytes())
        self.install.side_effect = install
        with patch('builtins.input', side_effect=AssertionError):
            self.init('--install-tools', '--non-interactive')
        self.assertEqual((self.root/'package.json').read_bytes(), setup.MANIFEST.read_bytes())

    def test_fail_closed_if_unverified(self):
        before = os.environ['PATH']
        with self.assertRaisesRegex(ValueError,'Verification failed'):
            self.init('--yes')
        self.assertFalse(self.root.exists())
        self.assertNotIn('Next:',self.out.getvalue())
        self.assertEqual(before, os.environ['PATH'])

    def test_install_error_never_reports_success(self):
        self.inspector.return_value = ['remotion','agent']
        self.install.side_effect = subprocess.CalledProcessError(17,'npm')
        with self.assertRaisesRegex(ValueError,'Failed to install remotion'):
            self.init('--install-tools')
        self.install.assert_called_once()
        self.assertFalse(self.root.exists())
        self.assertNotIn('Next:',self.out.getvalue())

    def test_actual_cli_refusal(self):
        home = Path(__file__).resolve().parents[1]
        proc = subprocess.run([sys.executable, '-B', '-m', 'datvid', 'init', str(self.root),
                               '--ai', 'codex', '--model', 'tiny'], input='n\n',
                              cwd=home, capture_output=True, encoding='utf8', timeout=60,
                              env=dict(os.environ, PATH='', PYTHONUTF8='1'))
        self.assertEqual(proc.returncode, 1)
        self.assertIn('Install all missing required tools now?', proc.stdout)
        self.assertIn('Initialization stopped', proc.stderr)
        self.assertFalse(self.root.exists())

    def test_cached_models_and_remotion(self):
        tools = setup.tools
        with chdir(self.root.parent), patch.dict(os.environ, XDG_CACHE_HOME=str(self.root.parent/'cache')):
            self.assertEqual(tools.model_file('large'), 'large-v3.pt')
            self.assertEqual(tools.model_file('turbo'), 'large-v3-turbo.pt')
            cache = Path('cache/whisper')
            cache.mkdir(parents=True)
            (cache/'tiny.pt').write_bytes(b'weights')
            self.assertEqual(tools.model_directory('tiny'),cache.resolve())
            Path('package.json').write_bytes(setup.MANIFEST.read_bytes())
            packages = json.loads(setup.MANIFEST.read_bytes())['dependencies']
            for pkg, version in packages.items():
                f = Path('node_modules')/pkg/'package.json'
                f.parent.mkdir(parents=True)
                f.write_text(json.dumps({'version':version}))
            tools.RCLI.parent.mkdir(parents=True)
            tools.RCLI.touch()
            self.assertFalse(tools.remotion_ready())
            chrome = Path('node_modules/.remotion/chrome-headless-shell/linux64/chrome-headless-shell')
            chrome.parent.mkdir(parents=True)
            chrome.write_bytes(b'executable')
            self.assertTrue(tools.remotion_ready())

