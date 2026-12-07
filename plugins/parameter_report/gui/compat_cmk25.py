"""Checkmk 2.5 adapter of the web pages: GUI helpers where 2.5 has them.

Only in the MKP for Checkmk 2.5; gui/compat.py re-exports these names.
"""

from cmk.gui.breadcrumb import Breadcrumb
from cmk.gui.htmllib.header import make_header
from cmk.gui.htmllib.html import html
from cmk.gui.pages import PageContext
from cmk.gui.type_defs import IconNames, StaticIcon
from cmk.gui.utils.csrf_token import check_csrf_token as _check_csrf_token
from cmk.gui.utils.escaping import escape
from cmk.gui.utils.html import HTML
from cmk.gui.utils.transaction_manager import transactions
from cmk.gui.utils.urls import makeuri_contextless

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


def page_header(ctx: PageContext, title: str, breadcrumb: Breadcrumb) -> None:
    make_header(html, title, breadcrumb)


def check_transaction() -> bool:
    """Whether the request carries a valid, unused transaction id (no double submit)."""
    return transactions.check_transaction()


def check_csrf_token() -> None:
    """Raise if the POST does not carry the CSRF token of this session."""
    _check_csrf_token()
