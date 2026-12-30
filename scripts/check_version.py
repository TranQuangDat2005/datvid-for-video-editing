"""Check packaging and CLI versions before building a GitHub release."""
import os
import re
import runpy
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check(version: str, cli_version: str, ref: str) -> None:
    if version != cli_version:
        raise ValueError(f"CLI version {cli_version} differs from package {version}")
    if ref.startswith("refs/tags/"):
        tag = ref.removeprefix("refs/tags/")
        if not re.fullmatch(r"v(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", tag):
            raise ValueError(f"Expected vMAJOR.MINOR.PATCH, got {tag!r}")
        if tag != f"v{version}":
            raise ValueError(f"Tag {tag} does not match package v{version}")


if __name__ == "__main__":
    with (ROOT / "pyproject.toml").open("rb") as config:
        version = tomllib.load(config)["project"]["version"]
    cli = runpy.run_path(str(ROOT / "datvid" / "__init__.py"))["__version__"]
    check(version, cli, os.environ.get("GITHUB_REF", ""))
    print(f"DatVid {version} verified")
