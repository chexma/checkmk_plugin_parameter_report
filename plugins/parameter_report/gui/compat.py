"""cmk.gui names that moved between Checkmk versions: one import place for the pages.

Checkmk 3.0 moved several helpers from cmk.gui.utils to cmk.web.utils and the
page header to cmk.gui.header. Each name is taken from its 3.0 place first,
else from its 2.5 place. Everything else the pages use is unchanged.
"""

import inspect

from cmk.gui.breadcrumb import Breadcrumb
from cmk.gui.htmllib.html import html
from cmk.gui.http import request
from cmk.gui.logged_in import user
from cmk.gui.pages import PageContext
from cmk.gui.utils.transaction_manager import TransactionManager, transactions

try:  # Checkmk 3.0
    from cmk.gui.header import make_header
    from cmk.web.utils.csrf_token import check_csrf_token as _check_csrf_token
    from cmk.web.utils.escaping import escape
    from cmk.web.utils.html import HTML
    from cmk.web.utils.icons import IconNames, StaticIcon
    from cmk.web.utils.urls import makeuri_contextless
except ImportError:  # Checkmk 2.5
    from cmk.gui.htmllib.header import make_header
    from cmk.gui.type_defs import IconNames, StaticIcon
    from cmk.gui.utils.csrf_token import check_csrf_token as _check_csrf_token
    from cmk.gui.utils.escaping import escape
    from cmk.gui.utils.html import HTML
    from cmk.gui.utils.urls import makeuri_contextless

# 3.0 wants the GUI settings as keywords, 2.5 takes (writer, title, breadcrumb)
HEADER_TAKES_CONFIG = "debug" in inspect.signature(make_header).parameters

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
    """Page header with title and breadcrumb; 3.0 wants the GUI settings passed in."""
    if not HEADER_TAKES_CONFIG:
        make_header(html, title, breadcrumb)
        return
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


# 3.0: check_transaction(request), 2.5: check_transaction()
_TRANSACTION_TAKES_REQUEST = (
    "request" in inspect.signature(TransactionManager.check_transaction).parameters
)


def check_transaction() -> bool:
    """Whether the request carries a valid, unused transaction id (no double submit)."""
    if _TRANSACTION_TAKES_REQUEST:
        return transactions.check_transaction(request)
    return transactions.check_transaction()


# 3.0: check_csrf_token(session, request, i18n=...), 2.5: check_csrf_token()
_CSRF_TAKES_SESSION = "session" in inspect.signature(_check_csrf_token).parameters


def check_csrf_token() -> None:
    """Raise if the POST does not carry the CSRF token of this session."""
    if _CSRF_TAKES_SESSION:
        from cmk.gui.i18n import _
        from cmk.gui.session import session

        _check_csrf_token(session, request, i18n=_)
        return
    _check_csrf_token()
