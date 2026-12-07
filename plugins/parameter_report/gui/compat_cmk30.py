"""Checkmk 3.0 adapter of the web pages: GUI helpers where 3.0 has them.

Only in the MKP for Checkmk 3.0; gui/compat.py re-exports these names.
Differences to 2.5: helpers moved from cmk.gui.utils to cmk.web.utils, the
page header to cmk.gui.header (with the GUI settings as keywords), and
check_transaction / check_csrf_token take the request (and session).
"""

from cmk.gui.breadcrumb import Breadcrumb
from cmk.gui.header import make_header
from cmk.gui.htmllib.html import html
from cmk.gui.http import request
from cmk.gui.i18n import _
from cmk.gui.logged_in import user
from cmk.gui.pages import PageContext
from cmk.gui.session import session
from cmk.gui.utils.transaction_manager import transactions
from cmk.web.utils.csrf_token import check_csrf_token as _check_csrf_token
from cmk.web.utils.escaping import escape
from cmk.web.utils.html import HTML
from cmk.web.utils.icons import IconNames, StaticIcon
from cmk.web.utils.urls import makeuri_contextless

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
    config = ctx.config
    make_header(
        html,
        title=title,
        breadcrumb=breadcrumb,
        debug=config.debug,
        lang=user.language,
        inject_js_profiling_code=config.inject_js_profiling_code,
        load_frontend_vue=config.load_frontend_vue,
        custom_style_sheet=config.custom_style_sheet,
        screenshotmode=config.screenshotmode,
        inline_help_as_text=user.inline_help_as_text,
        hide_suggestions=not user.get_tree_state("suggestions", "all", True),
        user_role_ids=user.role_ids,
    )


def check_transaction() -> bool:
    """Whether the request carries a valid, unused transaction id (no double submit)."""
    return transactions.check_transaction(request)


def check_csrf_token() -> None:
    """Raise if the POST does not carry the CSRF token of this session."""
    _check_csrf_token(session, request, i18n=_)
