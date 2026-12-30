"""Write GitHub release notes from the tagged commit range."""
import html
import re
import subprocess
import sys


def git(*args):
    return subprocess.check_output(["git", *args], encoding="utf-8").strip()


def notes(tag, repo):
    if not re.fullmatch(r"v\d+\.\d+\.\d+", tag):
        raise ValueError("Expected vMAJOR.MINOR.PATCH")
    url = f"https://github.com/{repo}"
    tags = git("tag", "--merged", tag, "--sort=-version:refname").splitlines()
    previous = next((t for t in tags if t != tag and re.fullmatch(r"v\d+\.\d+\.\d+", t)), None)
    span = f"{previous}..{tag}" if previous else tag
    subjects = git("log", "--no-merges", "--format=%s", span).splitlines()
    changes = [s for s in subjects if not re.fullmatch(r"Release v\d+\.\d+\.\d+", s)]
    lines = [
        "## Install", "", "```sh",
        f"uv tool install --force git+{url}.git@{tag}",
        "datvid init my-project", "```", "",
        "## What's Changed", "",
    ]
    for subject in changes or [git("log", "-1", "--format=%s", tag)]:
        lines.append("- " + html.escape(subject, quote=False))
    link = f"compare/{previous}...{tag}" if previous else f"commits/{tag}"
    return "\n".join([*lines, "", f"**Full Changelog**: {url}/{link}"])


if __name__ == "__main__":
    print(notes(*sys.argv[1:]))
