import csv
import io
import json

import pytest
from cmk_addons.plugins.parameter_report.lib import export_csv, runstate
from cmk_addons.plugins.parameter_report.lib.export_csv import COLUMNS, write_csv
from cmk_addons.plugins.parameter_report.lib.model import (
    HostReport,
    Origin,
    ParamSet,
    ParamValue,
    ServiceReport,
)

SECRET = ("cmk_postprocessed", "explicit_password", ("uuid1", "s3cret"))


def _cpu():
    return ServiceReport(
        "CPU load",
        "cpu_loads",
        None,
        (
            ParamSet(
                None,
                (
                    ParamValue("levels", (5.0, 10.0), Origin.RULE),
                    ParamValue("average", 15, Origin.DEFAULT),
                ),
                always=(("24X7", "Always"),),
            ),
            ParamSet("business", (ParamValue("levels", (2.0, 4.0), Origin.RULE),), alias="Office"),
        ),
        servicegroups=("cpu", "linux"),
        enforced=True,
    )


def _hosts():
    return (
        HostReport(
            "web01",
            folder="linux/web",
            services=(
                _cpu(),
                ServiceReport("Uptime", "uptime", None, (ParamSet(None, ()),)),
                ServiceReport(
                    "HTTP api",
                    "http",
                    "api",
                    (ParamSet(None, (ParamValue("auth", {"pw": SECRET}, Origin.RULE),)),),
                ),
            ),
        ),
        HostReport("empty01"),
        HostReport("broken01", error="TimeoutError: boom"),
    )


def _read(path, dialect="plain"):
    encoding = "utf-8-sig" if dialect == "excel" else "utf-8"
    delimiter = ";" if dialect == "excel" else ","
    with path.open(encoding=encoding, newline="") as fh:
        rows = list(csv.reader(fh, delimiter=delimiter))
    return rows[0], [dict(zip(rows[0], row)) for row in rows[1:]]


def test_columns():
    assert COLUMNS == (
        "site",
        "host",
        "folder",
        "service",
        "check_plugin",
        "item",
        "timeperiod",
        "timeperiod_alias",
        "always_active",
        "parameter",
        "value",
        "value_json",
        "origin",
        "enforced",
        "servicegroups",
        "error",
    )


def test_rows_of_a_service(tmp_path):
    path = tmp_path / "r.csv"
    count = write_csv(_hosts(), "mysite", path, "plain")
    header, rows = _read(path)
    assert header == list(COLUMNS)
    assert count == len(rows) == 7
    levels, average, business = rows[:3]
    assert levels == {
        "site": "mysite",
        "host": "web01",
        "folder": "linux/web",
        "service": "CPU load",
        "check_plugin": "cpu_loads",
        "item": "",
        "timeperiod": "",
        "timeperiod_alias": "",
        "always_active": "24X7",
        "parameter": "levels",
        "value": "5.0 / 10.0",
        "value_json": "[5.0, 10.0]",
        "origin": "rule",
        "enforced": "yes",
        "servicegroups": "cpu, linux",
        "error": "",
    }
    assert (average["parameter"], average["value_json"], average["origin"]) == (
        "average",
        "15",
        "default",
    )
    assert business["timeperiod"] == "business"
    assert business["timeperiod_alias"] == "Office"
    assert business["always_active"] == ""
    assert business["value"] == "2.0 / 4.0"


def test_rows_without_parameters(tmp_path):
    path = tmp_path / "r.csv"
    write_csv(_hosts(), "mysite", path, "plain")
    _header, rows = _read(path)
    uptime, http, empty, broken = rows[3:]
    assert uptime["service"] == "Uptime" and uptime["enforced"] == "no"
    assert uptime["parameter"] == uptime["value"] == uptime["value_json"] == ""
    assert uptime["origin"] == ""
    assert http["item"] == "api"
    assert empty["host"] == "empty01" and empty["service"] == "" and empty["error"] == ""
    assert broken["host"] == "broken01" and broken["error"] == "TimeoutError: boom"
    assert broken["service"] == ""


def test_no_secret_in_the_file(tmp_path):
    path = tmp_path / "r.csv"
    write_csv(_hosts(), "mysite", path, "excel")
    raw = path.read_text(encoding="utf-8-sig")
    assert "s3cret" not in raw
    _header, rows = _read(path, "excel")
    http = rows[4]
    assert http["value"] == "{pw: ***}"
    assert json.loads(http["value_json"]) == {"pw": "***"}


def test_value_json_is_unicode_and_handles_odd_objects(tmp_path):
    class Odd:
        def __str__(self):
            return "odd"

    svc = ServiceReport(
        "S", "p", None, (ParamSet(None, (ParamValue("k", {"ä": Odd(), 1: None}, Origin.RULE),)),)
    )
    path = tmp_path / "r.csv"
    write_csv((HostReport("h", services=(svc,)),), "s", path, "plain")
    _header, rows = _read(path)
    assert rows[0]["value_json"] == '{"ä": "odd", "1": null}'


def test_plain_dialect_round_trip(tmp_path):
    tricky = 'semi;colon, comma "quoted"\nnew line'
    svc = ServiceReport("S", "p", None, (ParamSet(None, (ParamValue("k", tricky, Origin.RULE),)),))
    path = tmp_path / "r.csv"
    write_csv((HostReport("=cmd", services=(svc,)),), "s", path, "plain")
    raw = path.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert raw.startswith(b"site,host,")
    assert b"\r\n" in raw
    _header, rows = _read(path)
    assert rows[0]["value"] == tricky
    assert rows[0]["host"] == "=cmd"  # plain: unchanged


def test_excel_dialect_encoding(tmp_path):
    path = tmp_path / "r.csv"
    write_csv(_hosts(), "mysite", path, "excel")
    raw = path.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbfsite;host;folder;")


@pytest.mark.parametrize(
    "cell, expected",
    [
        ("=cmd|' /C calc'!A0", "'=cmd|' /C calc'!A0"),
        ("@SUM(1)", "'@SUM(1)"),
        ("+x", "'+x"),
        ("-x", "'-x"),
        ("\tx", "'\tx"),
        ("\rx", "'\rx"),
        ("-5", "-5"),
        ("-0.5", "-0.5"),
        ("+3", "+3"),
        ("-1e5", "-1e5"),
        ("plain", "plain"),
        ("", ""),
    ],
)
def test_excel_formula_cells_are_neutralised(cell, expected):
    assert export_csv.excel_cell(cell) == expected


def test_excel_cuts_long_cells_plain_keeps_them(tmp_path):
    long = "x" * 40_000
    svc = ServiceReport("S", "p", None, (ParamSet(None, (ParamValue("k", long, Origin.RULE),)),))
    hosts = (HostReport("h", services=(svc,)),)
    excel, plain = tmp_path / "e.csv", tmp_path / "p.csv"
    write_csv(hosts, "s", excel, "excel")
    write_csv(hosts, "s", plain, "plain")
    value = _read(excel, "excel")[1][0]["value"]
    assert value == "x" * 32_000 + " … [truncated]"
    assert _read(plain)[1][0]["value"] == long


@pytest.mark.parametrize("error", [RuntimeError("boom"), runstate.Cancelled("SIGTERM")])
def test_failure_leaves_no_file(tmp_path, monkeypatch, error):
    def rows(hosts, site):
        yield ("a",) * len(COLUMNS)
        raise error

    monkeypatch.setattr(export_csv, "rows", rows)
    path = tmp_path / "r.csv"
    with pytest.raises(type(error)):
        write_csv(_hosts(), "s", path, "plain")
    assert list(tmp_path.iterdir()) == []


def test_replaces_atomically_and_leaves_no_part(tmp_path):
    path = tmp_path / "r.csv"
    path.write_text("old")
    write_csv(_hosts(), "s", path, "plain")
    assert [p.name for p in tmp_path.iterdir()] == ["r.csv"]
    assert io.StringIO(path.read_text()).readline().startswith("site,")
