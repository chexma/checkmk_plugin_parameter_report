# Changelog

## [0.3.0] - 2026-12-07

- Mail subject with placeholders: `mail_subject` (base or profile, web page
  section *Mail*), e.g. `"[{site}] {title} {date}: {errors} host(s) with
  errors"`. Placeholders: `{site}`, `{profile}`, `{title}`, `{date}`,
  `{hosts}`, `{services}`, `{errors}`, `{formats}`, `{version}`,
  `{edition}`, `{started_by}`; an unknown one is an error when saving.
  Empty keeps the previous subject.
- `max_attachment_mb` defaults to 15 instead of 10. This is above Postfix's
  default `message_size_limit` (about 10 MB): raise that limit, or a mail
  that is too large for the MTA is sent again without attachments.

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
