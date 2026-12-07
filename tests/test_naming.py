from datetime import datetime

from cmk_addons.plugins.parameter_report.lib.naming import file_stem
from cmk_addons.plugins.parameter_report.lib.settings import Settings

WHEN = datetime(2026, 3, 5, 6, 7)
DEFAULT = "parameter_report_20260305_060700_ab12"


def test_empty_template_keeps_the_stored_name():
    assert file_stem(Settings(), "cmk", WHEN, DEFAULT) == DEFAULT


def test_every_placeholder():
    settings = Settings(
        profile="kunde_a",
        cover_title="Review",
        file_name="{site}_{profile}_{title}_{date}_{time}_{year}-{month}-{day}_KW{week}",
    )
    assert (
        file_stem(settings, "cmk", WHEN, DEFAULT)
        == "cmk_kunde_a_Review_2026-03-05_06-07_2026-03-05_KW10"
    )


def test_default_title_and_empty_profile():
    settings = Settings(file_name="{title} {profile} {month}")
    assert file_stem(settings, "cmk", WHEN, DEFAULT) == "Check Parameter Report 03"


def test_characters_a_file_name_cannot_hold_become_underscores():
    settings = Settings(cover_title='a/b\\c:d*e?f"g<h>i|j', file_name="{title}")
    assert file_stem(settings, "cmk", WHEN, DEFAULT) == "a_b_c_d_e_f_g_h_i_j"


def test_no_hidden_file_and_no_empty_name():
    assert file_stem(Settings(file_name="..{profile}"), "cmk", WHEN, DEFAULT) == DEFAULT
    settings = Settings(cover_title=". x .", file_name="{title}")
    assert file_stem(settings, "cmk", WHEN, DEFAULT) == "x"


def test_long_names_are_cut():
    settings = Settings(cover_title="x" * 200, file_name="{title}")
    assert file_stem(settings, "cmk", WHEN, DEFAULT) == "x" * 120
