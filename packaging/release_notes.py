"""Text of a GitHub release: the packages and the Changelog section of the version.

Usage (in CI):
  python3 packaging/release_notes.py <version> <Changelog.md> <dir with .mkp> <output>
      [<line>=<tested Checkmk version> ...]

Each <line>=<version> marks the package of that Checkmk line as a preview,
e.g. 3.0=3.0.0-2026.12.07 while Checkmk 3.0 is not released.
"""

from __future__ import annotations

import re
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

LINE = re.compile(r"-cmk(\d+\.\d+)\.mkp$")


def section(changelog: str, version: str) -> str:
    """Body of '## [<version>] - <date>' up to the next '## ' heading."""
    match = re.search(
        rf"^## \[{re.escape(version)}\][^\n]*\n(.*?)(?=^## |\Z)", changelog, re.M | re.S
    )
    if not match:
        raise SystemExit(f"no section for {version} in Changelog.md")
    return match.group(1).strip()


def release_text(
    changelog: str, version: str, assets: Sequence[str], preview: Mapping[str, str]
) -> str:
    rows = []
    for asset in sorted(assets):
        match = LINE.search(asset)
        if not match:
            continue
        line = match.group(1)
        target = f"Checkmk {line}"
        if line in preview:
            target += f" (preview, tested against {preview[line]})"
        rows.append(f"| `{asset}` | {target} |")
    return (
        "## Packages\n\n"
        "Install only the package of your Checkmk version; Checkmk refuses to enable "
        "the other one. After an update of Checkmk to a new version, install the "
        "package for it (the configuration is kept).\n\n"
        "| File | For |\n|---|---|\n" + "\n".join(rows) + "\n\n"
        "## Changes\n\n" + section(changelog, version) + "\n"
    )


def main(argv: list[str]) -> None:
    version, changelog, directory, output, *previews = argv
    preview = dict(item.split("=", 1) for item in previews)
    assets = [path.name for path in Path(directory).glob("*.mkp")]
    text = release_text(Path(changelog).read_text(), version, assets, preview)
    Path(output).write_text(text)


if __name__ == "__main__":
    main(sys.argv[1:])
