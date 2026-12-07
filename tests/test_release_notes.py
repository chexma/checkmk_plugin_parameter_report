"""GitHub release text: the Changelog section of the version plus the packages."""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _module():
    spec = importlib.util.spec_from_file_location(
        "release_notes", ROOT / "packaging" / "release_notes.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


notes = _module()

CHANGELOG = """# Changelog

## [0.4.0] - 2026-12-07

- New thing.
- Other thing,
  over two lines.

## [0.3.1] - 2026-12-07

- Old thing.
"""


def test_section_of_a_version():
    assert notes.section(CHANGELOG, "0.4.0") == ("- New thing.\n- Other thing,\n  over two lines.")
    assert notes.section(CHANGELOG, "0.3.1") == "- Old thing."


def test_missing_version():
    with pytest.raises(SystemExit, match="no section for 0.5.0 in Changelog.md"):
        notes.section(CHANGELOG, "0.5.0")


def test_release_text_lists_both_packages():
    text = notes.release_text(
        CHANGELOG,
        "0.4.0",
        ["parameter_report-0.4.0-cmk2.5.mkp", "parameter_report-0.4.0-cmk3.0.mkp"],
        preview={"3.0": "3.0.0-2026.12.07"},
    )
    assert text.startswith("## Packages\n")
    assert "| `parameter_report-0.4.0-cmk2.5.mkp` | Checkmk 2.5 |" in text
    assert (
        "| `parameter_report-0.4.0-cmk3.0.mkp` | Checkmk 3.0 (preview, tested against "
        "3.0.0-2026.12.07) |" in text
    )
    assert "Install only the package of your Checkmk version" in text
    assert text.endswith("## Changes\n\n- New thing.\n- Other thing,\n  over two lines.\n")


def test_release_text_without_the_preview_package():
    text = notes.release_text(
        CHANGELOG, "0.4.0", ["parameter_report-0.4.0-cmk2.5.mkp"], preview={"3.0": "x"}
    )
    assert "cmk3.0" not in text and "Checkmk 3.0" not in text


def test_main_writes_the_file(tmp_path):
    changelog = tmp_path / "Changelog.md"
    changelog.write_text(CHANGELOG)
    (tmp_path / "parameter_report-0.4.0-cmk2.5.mkp").write_bytes(b"x")
    out = tmp_path / "notes.md"
    notes.main(["0.4.0", str(changelog), str(tmp_path), str(out), "3.0=3.0.0-2026.12.07"])
    assert "| `parameter_report-0.4.0-cmk2.5.mkp` | Checkmk 2.5 |" in out.read_text()
