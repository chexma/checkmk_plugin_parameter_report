"""MKP manifest for one Checkmk version, derived from the manifest file "package".

Each Checkmk version gets its own MKP: the same name and code, but
- version "<version>+cmk<line>" (build metadata: Checkmk sorts both the same),
- its own compatibility range (min_required, usable_until),
- only its own version adapters (files named *_cmk25.py, *_cmk30.py, ...).

Usage: python3 packaging/manifest.py <line> <output file>   (line: 2.5 or 3.0)
"""

from __future__ import annotations

import ast
import pprint
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

TARGETS: dict[str, dict[str, str]] = {
    "2.5": {
        "min_required": "2.5.0",
        "usable_until": "2.6.0",
        "note": "This package is for Checkmk 2.5.",
    },
    "3.0": {
        "min_required": "3.0.0",
        "usable_until": "3.1.0",
        "note": "This package is for Checkmk 3.0.",
    },
}
ADAPTER = re.compile(r"_cmk(\d)(\d+)\.py$")


def _line_of(path: str) -> str | None:
    """'3.0' for .../collector_cmk30.py, None for a file every package ships."""
    match = ADAPTER.search(path)
    return f"{match.group(1)}.{match.group(2)}" if match else None


def target_manifest(base: dict, line: str) -> dict:
    if line not in TARGETS:
        raise SystemExit(f"unknown Checkmk version {line} (known: {', '.join(TARGETS)})")
    target = TARGETS[line]
    files = dict(base["files"])
    files["cmk_addons_plugins"] = [
        path for path in base["files"]["cmk_addons_plugins"] if _line_of(path) in (None, line)
    ]
    return {
        **base,
        "version": f"{base['version']}+cmk{line}",
        "version.min_required": target["min_required"],
        "version.usable_until": target["usable_until"],
        "description": f"{base['description']}\n\n{target['note']}",
        "files": files,
    }


def asset_name(manifest: dict) -> str:
    """File name on GitHub: '+' replaced, e.g. parameter_report-0.4.0-cmk3.0.mkp."""
    return f"{manifest['name']}-{manifest['version'].replace('+', '-')}.mkp"


def main(argv: list[str]) -> None:
    line, output = argv
    base = ast.literal_eval((ROOT / "package").read_text())
    Path(output).write_text(pprint.pformat(target_manifest(base, line)) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
