import unittest

from scripts.check_version import check


class ReleaseVersionTest(unittest.TestCase):
    def test_matching_tag(self):
        check("1.0.0", "1.0.0", "refs/tags/v1.0.0")

    def test_normal_builds(self):
        for ref in ("", "refs/heads/main", "refs/pull/1/merge"):
            check("1.0.0", "1.0.0", ref)

    def test_wrong_tag(self):
        with self.assertRaises(ValueError):
            check("1.0.0", "1.0.0", "refs/tags/v1.0.1")

    def test_malformed_tag(self):
        for version in ("1", "01.2.3", "1.2.3rc1", "1.0.0/test"):
            with self.subTest(version=version), self.assertRaises(ValueError):
                check(version, version, f"refs/tags/v{version}")

    def test_inconsistent_cli(self):
        with self.assertRaises(ValueError):
            check("1.0.0", "1.0.1", "refs/heads/main")


class PatchTest(unittest.TestCase):
    def test_patch(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from scripts.bump_patch import bump

        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "datvid").mkdir()
            package = root / "pyproject.toml"
            cli = root / "datvid/__init__.py"
            package.write_text('[project]\nversion = "2.3.9"\n')
            cli.write_text('__version__ = "2.3.8"\n')
            with self.assertRaises(ValueError):
                bump(root)
            cli.write_text('__version__ = "2.3.9"\n')
            self.assertEqual(bump(root), "v2.3.10")
            self.assertEqual(bump(root), "v2.3.11")
