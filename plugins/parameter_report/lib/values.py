"""Parameter values as text, shared by the PDF and the CSV.

No reportlab or Checkmk imports: the CSV export uses this without the PDF stack.
"""

from __future__ import annotations

from collections.abc import Mapping

MASK = "***"


def mask_secrets(value: object) -> object:
    """The value with every password replaced; recursive through tuples, lists and mappings.

    Explicit passwords become MASK, stored passwords {"password_store": <id>}.
    """
    match value:
        case ("cmk_postprocessed", "explicit_password", _):
            return MASK
        case ("cmk_postprocessed", "stored_password", (password_id, _)):
            return {"password_store": password_id}
    if isinstance(value, tuple):
        return tuple(mask_secrets(v) for v in value)
    if isinstance(value, list):
        return [mask_secrets(v) for v in value]
    if isinstance(value, Mapping):
        return {k: mask_secrets(v) for k, v in value.items()}
    return value


def format_value(value: object, _nested: bool = False) -> str:
    """Human readable form of a parameter value (tuples as 'a / b')."""
    if value is None:
        return "–"
    if isinstance(value, bool):
        return "yes" if value else "no"
    match value:
        # Password fields after Checkmk's postprocessing: never print the secret
        case ("cmk_postprocessed", "explicit_password", _):
            return MASK
        case ("cmk_postprocessed", "stored_password", (password_id, _)):
            return f"Password store: {password_id}"
    if isinstance(value, (tuple, list)):
        if not value:
            return "–"
        text = " / ".join(format_value(v, True) for v in value)
        return f"({text})" if _nested else text
    if isinstance(value, Mapping):
        return "{" + ", ".join(f"{k}: {format_value(v)}" for k, v in value.items()) + "}"
    return str(value)
