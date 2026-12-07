"""Every module that uses Checkmk internals imports on this Checkmk version.

Runs without test hosts (also in GitHub Actions), so a module that moved in a
new Checkmk version fails here instead of only in the site tests. The web
pages would otherwise fail silently: the GUI loader swallows import errors.
"""

import importlib

import pytest

MODULES = (
    "lib.collector",
    "lib.mailer",
    "lib.schedules",
    "gui.common",
    "gui.config_page",
    "gui.create_page",
    "gui.pages",
)


@pytest.mark.parametrize("module", MODULES)
def test_module_imports(module):
    importlib.import_module(f"cmk_addons.plugins.parameter_report.{module}")


def test_collector_internals_resolve():
    from cmk_addons.plugins.parameter_report.lib import collector

    for name in collector.INTERNALS:
        assert callable(collector.INTERNALS[name]), name


def test_mail_and_schedule_internals_resolve():
    from cmk.utils.mail import MailString, default_from_address, send_mail_sendmail
    from cmk.utils.schedule import next_scheduled_time

    assert all(map(callable, (MailString, default_from_address, send_mail_sendmail)))
    assert callable(next_scheduled_time)
