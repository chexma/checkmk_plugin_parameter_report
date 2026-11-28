import json

from cmk_addons.plugins.parameter_report.lib.values import format_value, mask_secrets

EXPLICIT = ("cmk_postprocessed", "explicit_password", ("uuid1", "s3cret"))
STORED = ("cmk_postprocessed", "stored_password", ("my_pw_id", ""))


# --- format_value ------------------------------------------------------------


def test_format_value_scalars():
    assert format_value(None) == "–"
    assert format_value(True) == "yes"
    assert format_value(False) == "no"
    assert format_value(20) == "20"
    assert format_value("onmagic") == "onmagic"


def test_format_value_sequences_and_dicts():
    assert format_value((80.0, 90.0)) == "80.0 / 90.0"
    assert format_value(("fixed", (5.0, 10.0))) == "fixed / (5.0 / 10.0)"
    assert format_value([]) == "–"
    assert format_value({"both": ("perc", (0.01, 0.1))}) == "{both: perc / (0.01 / 0.1)}"


def test_format_value_unknown_object_uses_str():
    class Odd:
        def __str__(self):
            return "odd-thing"

    assert format_value(Odd()) == "odd-thing"


def test_explicit_password_is_redacted():
    text = format_value({"auth": ("user", EXPLICIT)})
    assert "s3cret" not in text
    assert "***" in text


def test_stored_password_shows_store_id_only():
    assert format_value(STORED) == "Password store: my_pw_id"


# --- mask_secrets ------------------------------------------------------------


def test_mask_explicit_password():
    assert mask_secrets(EXPLICIT) == "***"


def test_mask_stored_password_keeps_store_id():
    assert mask_secrets(STORED) == {"password_store": "my_pw_id"}


def test_mask_nested_in_tuples_lists_and_mappings():
    value = {"auth": ("user", EXPLICIT), "list": [STORED, 1], "plain": (1, 2)}
    assert mask_secrets(value) == {
        "auth": ("user", "***"),
        "list": [{"password_store": "my_pw_id"}, 1],
        "plain": (1, 2),
    }


def test_mask_leaves_other_values_alone():
    for value in ("text", 5, 1.5, None, True, (), {}, ("cmk_postprocessed", "other", 1)):
        assert mask_secrets(value) == value


def test_no_secret_in_json_of_masked_value():
    value = {"a": [("x", {"b": EXPLICIT})]}
    assert "s3cret" not in json.dumps(mask_secrets(value))
