"""GUI helpers of the running Checkmk version: one import place for the pages.

The names live in compat_cmk25.py or compat_cmk30.py; each MKP ships only the
module of its Checkmk version, this module re-exports it.
"""

import importlib

import cmk.ccc.version as cmk_version

from ..lib.model import adapter_suffix, checkmk_line

_NAME = f"{__package__}.compat_{adapter_suffix(cmk_version.__version__)}"
try:
    _adapter = importlib.import_module(_NAME)
except ModuleNotFoundError as exc:
    if exc.name != _NAME:
        raise
    raise RuntimeError(
        f"This parameter_report package is not for Checkmk "
        f"{checkmk_line(cmk_version.__version__)}: install the MKP built for it"
    ) from None

HTML = _adapter.HTML
IconNames = _adapter.IconNames
StaticIcon = _adapter.StaticIcon
check_csrf_token = _adapter.check_csrf_token
check_transaction = _adapter.check_transaction
escape = _adapter.escape
makeuri_contextless = _adapter.makeuri_contextless
page_header = _adapter.page_header

__all__ = [
    "HTML",
    "IconNames",
    "StaticIcon",
    "check_csrf_token",
    "check_transaction",
    "escape",
    "makeuri_contextless",
    "page_header",
]
