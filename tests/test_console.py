from contextlib import nullcontext
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from datvid import cli, console


class TerminalTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name) / 'op'
        self.output = StringIO()
        self.output.isatty = lambda: True
        self.enterContext(patch('sys.stdout', self.output))
        self.enterContext(patch('sys.stdin.isatty', return_value=True))
        self.enterContext(patch.object(console, 'terminal', return_value=nullcontext(True)))
        self.enterContext(patch.dict('os.environ', TERM='xterm'))
        self.enterContext(patch('shutil.get_terminal_size', return_value=console.os.terminal_size((80, 24))))
        self.tools = self.enterContext(patch.object(cli, 'ensure_tools'))
        self.key = self.enterContext(patch.object(console, 'read_key'))

    def test_bare_command(self):
        self.assertEqual(cli.dispatch([]), 0)
        output = self.output.getvalue()
        self.assertLess(output.index('DatVid by'), output.index('datvid init'))
        self.key.assert_not_called()
        self.tools.assert_not_called()

    def test_arrows(self):
        self.key.side_effect = ['up', 'down', 'down', '\r', 'up', '\r']
        cli.dispatch(['init', str(self.root)])
        config = json.loads((self.root / '.datvid/config.json').read_bytes())
        self.assertEqual((config['agent'], config['whisper_model']), ('claude', 'base'))
        for text in ['DatVid by', '▶  claude', '▶  base', 'Esc Cancel']:
            self.assertIn(text, self.output.getvalue())

    def test_defaults(self):
        self.key.side_effect = ['\r', '\n']
        cli.dispatch(['init', str(self.root)])
        self.tools.assert_called_once_with(self.root.resolve(), 'codex', 'small', False, False)

    def test_cancel_second_menu(self):
        self.key.side_effect = ['\r', '\x1b']
        with self.assertRaises(KeyboardInterrupt):
            cli.dispatch(['init', str(self.root)])
        self.tools.assert_not_called()
        self.assertFalse(self.root.exists())
        self.assertTrue(self.output.getvalue().endswith('\033[?25h\n'))

    def test_unattended(self):
        cli.dispatch(['init', str(self.root), '--non-interactive'])
        self.key.assert_not_called()
        self.assertNotIn('\033', self.output.getvalue())
