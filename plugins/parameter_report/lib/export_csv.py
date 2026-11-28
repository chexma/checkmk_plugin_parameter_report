"""CSV export of the effective parameters: one row per host, service, parameter set and value.

Works on the same model as the PDF (after only_differences/only_rule_values) and
imports neither Checkmk nor reportlab. Two dialects: "excel" (semicolon, BOM,
formula cells neutralised, long cells cut) for spreadsheets, "plain" (RFC 4180,
values unchanged) for scripts.
"""

from __future__ import annotations

import csv
import json
import os
import re
from collections.abc import Iterator, Sequence
from pathlib import Path

from .model import HostReport, ParamSet, ServiceReport
from .runstate import part_file
from .values import format_value, mask_secrets

COLUMNS = (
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
EXCEL_CELL_MAX = 32_000  # Excel holds at most 32,767 characters per cell
TRUNCATED = " … [truncated]"
FORMULA_START = ("=", "+", "-", "@", "\t", "\r")
NUMBER = re.compile(r"[+-]?\d+(\.\d+)?([eE][+-]?\d+)?")


def _row(host: HostReport, site: str, **cells: str) -> tuple[str, ...]:
    base = {"site": site, "host": host.name, "folder": host.folder, **cells}
    return tuple(base.get(column, "") for column in COLUMNS)


def _service_cells(svc: ServiceReport) -> dict[str, str]:
    return {
        "service": svc.description,
        "check_plugin": svc.check_plugin,
        "item": svc.item or "",
        "enforced": "yes" if svc.enforced else "no",
        "servicegroups": ", ".join(svc.servicegroups),
    }


def _set_cells(ps: ParamSet) -> dict[str, str]:
    if ps.timeperiod is None:
        return {"always_active": ", ".join(name for name, _alias in ps.always)}
    return {"timeperiod": ps.timeperiod, "timeperiod_alias": ps.alias}


def _json(value: object) -> str:
    return json.dumps(mask_secrets(value), ensure_ascii=False, default=str)


def rows(hosts: Sequence[HostReport], site: str) -> Iterator[tuple[str, ...]]:
    """Data rows in COLUMNS order; hosts, services and values without data get one row each."""
    for host in hosts:
        if host.error:
            yield _row(host, site, error=host.error)
            continue
        if not host.services:
            yield _row(host, site)
            continue
        for svc in host.services:
            service = _service_cells(svc)
            written = False
            for ps in svc.param_sets:
                for pv in ps.values:
                    written = True
                    yield _row(
                        host,
                        site,
                        **service,
                        **_set_cells(ps),
                        parameter=pv.key,
                        value=format_value(pv.value),
                        value_json=_json(pv.value),
                        origin=str(pv.origin),
                    )
            if not written:
                yield _row(host, site, **service)


def excel_cell(cell: str) -> str:
    """Cell as Excel may open it: cut to its limit, a leading formula character escaped."""
    if len(cell) > EXCEL_CELL_MAX:
        cell = cell[:EXCEL_CELL_MAX] + TRUNCATED
    if cell.startswith(FORMULA_START) and not NUMBER.fullmatch(cell):
        cell = "'" + cell
    return cell


def write_csv(hosts: Sequence[HostReport], site: str, path: Path, dialect: str) -> int:
    """Write the CSV via a .part file renamed at the end; returns the number of data rows.

    On any failure (also a cancel) no file is left behind.
    """
    part = part_file(path, site)
    excel = dialect == "excel"
    count = 0
    try:
        with part.open("w", encoding="utf-8-sig" if excel else "utf-8", newline="") as fh:
            writer = csv.writer(fh, delimiter=";" if excel else ",", lineterminator="\r\n")
            writer.writerow(COLUMNS)
            for row in rows(hosts, site):
                writer.writerow([excel_cell(c) for c in row] if excel else row)
                count += 1
        os.replace(part, path)
    except BaseException:
        part.unlink(missing_ok=True)
        raise
    return count
