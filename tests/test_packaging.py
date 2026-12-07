"""One MKP per Checkmk version, built from the same source (packaging/manifest.py)."""

import ast
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "parameter_report"


def _module():
    spec = importlib.util.spec_from_file_location("manifest", ROOT / "packaging" / "manifest.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


manifest = _module()
BASE = ast.literal_eval((ROOT / "package").read_text())


def test_targets():
    assert set(manifest.TARGETS) == {"2.5", "3.0"}


@pytest.mark.parametrize(
    "line, own, other, until",
    [("2.5", "cmk25", "cmk30", "2.6.0"), ("3.0", "cmk30", "cmk25", "3.1.0")],
)
def test_target_manifest(line, own, other, until):
    m = manifest.target_manifest(BASE, line)
    assert m["name"] == BASE["name"]
    assert m["version"] == f"{BASE['version']}+cmk{line}"
    assert m["version.min_required"] == f"{line}.0"
    assert m["version.usable_until"] == until
    files = m["files"]["cmk_addons_plugins"]
    assert f"parameter_report/lib/collector_{own}.py" in files
    assert f"parameter_report/gui/compat_{own}.py" in files
    assert not [f for f in files if f"_{other}." in f]
    shared = [f for f in BASE["files"]["cmk_addons_plugins"] if "_cmk" not in f]
    assert [f for f in files if "_cmk" not in f] == shared
    assert m["files"]["bin"] == BASE["files"]["bin"] and m["files"]["gui"] == BASE["files"]["gui"]
    assert manifest.TARGETS[line]["note"] in m["description"]


def test_unknown_target():
    with pytest.raises(SystemExit, match="unknown Checkmk version 2.4"):
        manifest.target_manifest(BASE, "2.4")


def test_every_adapter_exists_for_every_version():
    adapters = {p.name for p in PLUGIN.rglob("*_cmk*.py")}
    stems = {name.rsplit("_cmk", 1)[0] for name in adapters}
    assert stems == {"collector", "compat"}
    for stem in stems:
        for line in manifest.TARGETS:
            assert f"{stem}_cmk{line.replace('.', '')}.py" in adapters


def test_asset_name():
    m = manifest.target_manifest(BASE, "3.0")
    assert manifest.asset_name(m) == f"parameter_report-{BASE['version']}-cmk3.0.mkp"


def test_written_manifest_is_in_mkp_formatting(tmp_path):
    out = tmp_path / "m"
    manifest.main(["2.5", str(out)])
    assert ast.literal_eval(out.read_text()) == manifest.target_manifest(BASE, "2.5")
