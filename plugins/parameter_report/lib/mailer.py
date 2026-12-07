"""Mail a finished report like Checkmk's report scheduler: sendmail, files attached.

The PDF is attached as it is, the CSV as ZIP (it shrinks to about a tenth).
"""

from __future__ import annotations

import io
import re
import signal
import zipfile
from collections.abc import Sequence
from email.message import EmailMessage
from email.utils import formatdate
from pathlib import Path

from .i18n import text, timestamp
from .model import ReportSummary
from .naming import file_stem
from .render import title as report_title
from .schedule_config import MailSettings
from .settings import PLACEHOLDER, Settings

SYSTEM_SENDMAIL = Path("/usr/sbin/sendmail")
MAX_LISTED_ERRORS = 20
SEND_TIMEOUT = 300  # seconds; sendmail runs while the report run lock is held
CONTROL = re.compile(r"[\x00-\x1f\x7f]+")


def default_sender() -> str:
    from cmk.utils.mail import default_from_address  # Checkmk's default, as for notifications

    return default_from_address()


def sendmail_available(root: Path) -> bool:
    return (root / "local/bin/sendmail").exists() or SYSTEM_SENDMAIL.exists()


def _send(message: EmailMessage, recipients: Sequence[str], sender: str) -> None:
    from cmk.utils.mail import MailString, send_mail_sendmail

    def on_alarm(_signum: int, _frame: object) -> None:
        raise TimeoutError(f"sendmail did not finish within {SEND_TIMEOUT} s")

    previous = signal.signal(signal.SIGALRM, on_alarm)
    signal.alarm(SEND_TIMEOUT)
    try:  # subprocess.run kills the child when the exception passes through it
        send_mail_sendmail(message, MailString(",".join(recipients)), MailString(sender))
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous)


def _body(
    files: Sequence[Path],
    summary: ReportSummary,
    settings: Settings,
    attached: bool,
    size_mb: float,
    limit_mb: int,
    send_failed: bool = False,
) -> str:
    lang = settings.language
    lines = [
        text(lang, "title"),
        "",
        f"{text(lang, 'site')}: {summary.site}",
        f"{text(lang, 'created')}: {timestamp(summary.generated_at, settings.date_format)}",
        f"{text(lang, 'hosts')}: {summary.host_count}",
        f"{text(lang, 'services')}: {summary.service_count}",
        f"{text(lang, 'hosts_with_errors')}: {len(summary.failed_hosts)}",
    ]
    for host, _error in summary.failed_hosts[:MAX_LISTED_ERRORS]:
        lines.append(f"  - {host}")
    if len(summary.failed_hosts) > MAX_LISTED_ERRORS:
        lines.append("  - …")
    lines.append("")
    lines += [f"{text(lang, 'mail_file')}: {path.name}" for path in files]
    if not attached:
        key = "mail_send_failed" if send_failed else "mail_too_large"
        lines += ["", text(lang, key, size=f"{size_mb:.1f}", limit=limit_mb)]
    return "\n".join(lines) + "\n"


def _attachment(path: Path, stem: str) -> tuple[bytes, str, str, str]:
    """(content, maintype, subtype, filename) of a report file as attached, named stem."""
    name = stem + path.suffix
    if path.suffix == ".pdf":
        return path.read_bytes(), "application", "pdf", name
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.write(path, name)
    return buffer.getvalue(), "application", "zip", f"{name}.zip"


def subject(files: Sequence[Path], summary: ReportSummary, settings: Settings) -> str:
    """Subject from mail_subject (placeholders replaced), or title and profile."""
    name = text(settings.language, "title")
    title = report_title(settings)
    if settings.mail_subject:
        values = {
            "site": summary.site,
            "profile": settings.profile,
            "title": title,
            "date": timestamp(summary.generated_at, settings.date_format),
            "hosts": str(summary.host_count),
            "services": str(summary.service_count),
            "errors": str(len(summary.failed_hosts)),
            "formats": ", ".join(sorted(path.suffix[1:].upper() for path in files)),
            "version": summary.version,
            "edition": summary.edition,
            "started_by": settings.started_by,
        }
        # validated: every placeholder is known; values must not start a new header line
        filled = PLACEHOLDER.sub(
            lambda m: CONTROL.sub(" ", values[m.group(1)]), settings.mail_subject
        )
        return " ".join(filled.split())
    result = title  # the default title is the product name: not repeated
    if result != name:
        result = text(settings.language, "mail_subject", title=result)
    if settings.profile:
        result += f" ({settings.profile})"
    return result


def compose(
    files: Sequence[Path],
    summary: ReportSummary,
    settings: Settings,
    mail: MailSettings,
    send_failed: bool = False,
) -> tuple[EmailMessage, bool, int]:
    """The message, whether the files are attached (send_failed: retry without them) and
    their size in bytes as attached.

    All or none: the limit applies to the sum of the attached files (PDF, CSV as ZIP);
    base64 makes the mail about a third larger than that.
    """
    stem = file_stem(settings, summary.site, summary.generated_at, files[0].stem) if files else ""
    attachments = [_attachment(path, stem) for path in files]
    size = sum(len(content) for content, *_rest in attachments)
    attached = not send_failed and size <= mail.max_attachment_mb * 1024 * 1024
    message = EmailMessage()
    message["Subject"] = subject(files, summary, settings)
    message["From"] = mail.sender or default_sender()
    message["To"] = ", ".join(settings.mail_to)
    message["Date"] = formatdate(localtime=True)
    message.set_content(
        _body(
            files,
            summary,
            settings,
            attached,
            size / 1024 / 1024,
            mail.max_attachment_mb,
            send_failed,
        )
    )
    if attached:
        for content, maintype, subtype, filename in attachments:
            message.add_attachment(content, maintype=maintype, subtype=subtype, filename=filename)
    return message, attached, size


def send_test(
    recipients: Sequence[str], language: str, mail: MailSettings, *, site: str, entry: str
) -> None:
    """Short mail without a report, to check the way to the recipients; raises on failure."""
    message = EmailMessage()
    message["Subject"] = text(language, "mail_test_subject")
    message["From"] = mail.sender or default_sender()
    message["To"] = ", ".join(recipients)
    message["Date"] = formatdate(localtime=True)
    message.set_content(text(language, "mail_test_body", site=site, entry=entry) + "\n")
    _send(message, list(recipients), str(message["From"]))


def send_report(
    files: Sequence[Path], summary: ReportSummary, settings: Settings, mail: MailSettings
) -> dict:
    """Send the report; the result (metadata "mail") says whether and why not attached.

    reason: None (attached or not sent), "size_limit" (over max_attachment_mb) or
    "rejected" (the mail server refused the mail with attachments; server_error).
    """
    result: dict = {
        "to": list(settings.mail_to),
        "sent": False,
        "attached": False,
        "error": None,
        "size_mb": None,
        "limit_mb": mail.max_attachment_mb,
        "reason": None,
        "server_error": None,
    }
    recipients = list(settings.mail_to)
    try:
        message, attached, size = compose(files, summary, settings, mail)
        result["size_mb"] = round(size / 1024 / 1024, 1)
        if not attached:
            result["reason"] = "size_limit"
        try:
            _send(message, recipients, str(message["From"]))
        except TimeoutError:
            raise  # a hanging sendmail would hang again
        except Exception as first:
            if not attached:
                raise
            # often the mail is too large for the MTA: retry once without the attachment
            message, _, _ = compose(files, summary, settings, mail, send_failed=True)
            try:
                _send(message, recipients, str(message["From"]))
            except Exception as second:
                raise RuntimeError(
                    f"{str(first) or type(first).__name__} "
                    f"(retry without attachment failed too: {str(second) or type(second).__name__})"
                ) from None
            attached = False
            result["reason"] = "rejected"
            result["server_error"] = str(first) or type(first).__name__
        result["attached"] = attached
    except Exception as exc:  # sendmail missing, exit code, unreadable file: the report stays
        result["error"] = str(exc) or type(exc).__name__
    else:
        result["sent"] = True
    return result
