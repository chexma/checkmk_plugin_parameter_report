# Changelog

## [0.4.0] - 2026-12-07

- One package per Checkmk version: `parameter_report-<version>-cmk2.5.mkp`
  (version `<version>+cmk2.5`, Checkmk 2.5.x) and, as a preview tested
  against the 3.0 daily build, `parameter_report-<version>-cmk3.0.mkp`
  (`<version>+cmk3.0`, Checkmk 3.0.x). Each contains only the version
  adapters of its Checkmk version; Checkmk refuses to enable the other one.
  After a Checkmk update to a new version, install the package for it.
- Built from one source: version-specific code in `lib/collector_cmk25.py` /
  `collector_cmk30.py` and `gui/compat_cmk25.py` / `compat_cmk30.py`;
  `packaging/manifest.py` derives the manifest per version. A tag builds both
  MKPs in GitHub Actions and creates one release; its text comes from this
  changelog.
- Collector: loads the configuration the way `cmk -D` does on each version
  (3.0 moved it to `cmk.plugins.checkmk.cli`, group accessors to
  `CoreObjectsConfig`).
- Web pages: moved GUI helpers are imported from one place
  (`gui/compat.py`). All JavaScript is in `gui/parameter_report.js`, served
  as a file (`parameter_report_js.py`, cached by the browser for a day, a
  content hash in its URL loads a new version at once); the pages contain no
  inline event handlers (refused by 3.0) and no inline scripts.
- New test `tests/test_checkmk_imports.py`: every module and Checkmk function
  the plugin uses must import, also without test hosts (GitHub Actions).

## [0.3.1] - 2026-12-07

- A mail sent without attachment now says why: the report page shows
  "mailed without attachment (size limit)" or "(rejected by the mail
  server)" with size, limit and the message of the mail server; before, a
  rejection by the mail server was shown as size limit. The metadata
  record `size_mb`, `limit_mb`, `reason` and `server_error`.

## [0.3.0] - 2026-12-07

- Mail subject with placeholders: `mail_subject` (base or profile, web page
  section *Mail*), e.g. `"[{site}] {title} {date}: {errors} host(s) with
  errors"`. Placeholders: `{site}`, `{profile}`, `{title}`, `{date}`,
  `{hosts}`, `{services}`, `{errors}`, `{formats}`, `{version}`,
  `{edition}`, `{started_by}`; an unknown one is an error when saving.
  Empty keeps the previous subject.
- File name with placeholders: `file_name` (base or profile, web page
  *Report content*) names downloads and mail attachments, e.g.
  `"Parameters {site} {year}-{month}"`. Placeholders: `{site}`,
  `{profile}`, `{title}`, `{date}`, `{time}`, `{year}`, `{month}`, `{day}`,
  `{week}`. The stored files keep their internal name; the metadata record
  the name (`file_name`).
- `max_attachment_mb` applies to the size of the attached files, no longer to
  the base64-encoded mail: a 12 MB report is attached under a 15 MB limit.
  The note in a mail without attachments names the limit.
- `max_attachment_mb` defaults to 15 instead of 10. The mail is about a third
  larger than its attachments, so raise Postfix's `message_size_limit`
  (default about 10 MB), or a mail too large for the MTA is sent again
  without attachments.

## [0.2.0] - 2026-11-28

- CSV export: `formats = ["pdf", "csv"]` writes the effective parameters
  also (or only) as CSV, one row per host, service, time period and
  parameter, with the value as text and as JSON, its origin and the Setup
  folder of the host. `csv_dialect` chooses `excel` (semicolon, BOM, formula
  cells neutralised) or `plain` (RFC 4180, for scripts). Passwords are
  masked in both value columns.
- Web pages: checkboxes *PDF*/*CSV* and *CSV dialect* in *Report content*,
  one download button per file, the formats in the summary of *Create
  report*.
- Mail: the CSV is attached as ZIP; `max_attachment_mb` applies to all
  attachments together.
- Reports are identified by their metadata file, which lists the written
  files (`files`, `sizes`); delete and retention remove all files of a
  report. If the PDF fails after the CSV was written, no file is left.

## [0.1.0] - 2026-10-12

First published version.

- `cmk-parameter-report`: PDF (A4 landscape) with all hosts of a site and
  the effective parameters of all services; the Checkmk configuration is
  loaded only once and the pages are rendered in parallel. Values that a
  rule changed from the plugin default are highlighted, passwords are
  masked.
- Cover page (title, customer, company, author, classification, note),
  clickable table of contents, a bookmark per host, report-wide page
  numbers.
- Host selection by Setup folder, host tag and host label; mode *Only
  changed parameters* (`changed_only`).
- Time-specific parameters: time periods that are always active count as
  switched on, rows for other time periods show only the differences;
  appendix "Time periods" with the definitions of the time periods used.
- Configuration in `~/etc/parameter_report.toml` (base) and profiles in
  `~/etc/parameter_report.d/<name>.toml` that contain only the differences.
- Web pages under *Setup › Maintenance › Check Parameter Report* for admins
  (permission `parameter_report.use`): create reports, progress, cancel,
  download, delete; configuration page for the base and the profiles.
- Schedules per base/profile (daily, weekly, monthly) in the
  `ui-job-scheduler` and mail with the PDF attached via sendmail; *Run now*
  and *Send test mail*; `--mail` on the command line.
- Language (`en`, `de`) and date format of PDF and mail can be chosen.
- Lock (one run per site), status file, metadata per PDF, retention via
  `retention_days`.
- Packaged as an MKP (Checkmk 2.5.0 up to, but not including, 2.6.0).
