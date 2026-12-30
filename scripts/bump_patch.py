"""Prepare the same patch version on every CI runner."""
from pathlib import Path
import runpy
import tomllib

if __package__:
    from .check_version import check
else:
    from check_version import check


def bump(root: Path) -> str:
    package = root / "pyproject.toml"
    cli = root / "datvid" / "__init__.py"
    with package.open("rb") as stream:
        current = tomllib.load(stream)["project"]["version"]
    check(current, runpy.run_path(str(cli))["__version__"], f"refs/tags/v{current}")
    prefix, patch = current.rsplit(".", 1)
    version = f"{prefix}.{int(patch) + 1}"
    updates = {}
    for path, key in ((package, "version"), (cli, "__version__")):
        data = path.read_bytes()
        old = f'{key} = "{current}"'.encode()
        if data.splitlines().count(old) != 1 or data.count(old) != 1:
            raise ValueError(f"Expected one version assignment in {path}")
        updates[path] = data.replace(old, f'{key} = "{version}"'.encode())
    for path, data in updates.items():
        path.write_bytes(data)
    return f"v{version}"


if __name__ == "__main__":
    print(bump(Path(__file__).resolve().parents[1]))
