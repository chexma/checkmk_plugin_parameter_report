"""Name of a report's files as people get them (download, mail attachment).

The stored files keep their internal name (report id); this name comes from
the setting file_name with placeholders. No Checkmk or reportlab imports.
"""

from __future__ import annotations

import re
from datetime import datetime

from .i18n import text
from .settings import PLACEHOLDER, Settings

MAX_STEM = 120
# Characters Windows, macOS or a mail client do not take in a file name
UNSAFE = re.compile(r'[\x00-\x1f\x7f/\\:*?"<>|]')


def safe_stem(stem: str, default: str) -> str:
    """stem with unsafe characters as _, without leading/trailing dots and blanks; else default."""
    cleaned = UNSAFE.sub("_", " ".join(stem.split()))[:MAX_STEM].strip(". ")
    return cleaned or default


def file_stem(settings: Settings, site: str, when: datetime, default: str) -> str:
    """File name without suffix from settings.file_name; default if it is empty."""
    if not settings.file_name:
        return default
    values = {
        "site": site,
        "profile": settings.profile,
        "title": settings.cover_title or text(settings.language, "title"),
        "date": when.strftime("%Y-%m-%d"),
        "time": when.strftime("%H-%M"),
        "year": when.strftime("%Y"),
        "month": when.strftime("%m"),
        "day": when.strftime("%d"),
        "week": f"{when.isocalendar().week:02d}",
    }
    return safe_stem(PLACEHOLDER.sub(lambda m: values[m.group(1)], settings.file_name), default)
