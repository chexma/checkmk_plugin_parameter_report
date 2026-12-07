# Check Parameter Report

A Checkmk extension that documents how a site is actually monitored: one PDF
with every host and the **effective check parameters of every service**,
i.e. the thresholds and options that result from all rules, discovery and
plugin defaults together.

In Checkmk this information is only visible one service at a time (or one
host at a time with `cmk -D`). The report puts it into a single document
that can be read, searched, archived and handed over:

- **Documentation and handover:** show a customer or another team what is
  monitored and with which thresholds, with a cover page, a table of
  contents and a bookmark per host.
- **Audits and reviews:** values that a rule changed are highlighted, so
  deviations from the plugin defaults stand out; an optional mode lists only
  these changed parameters.
- **Keeping track of changes:** reports are created on a schedule and sent
  by mail, so there is a dated record of the configuration.

Besides the parameters, every host page lists addresses, tags, labels,
groups, parents or cluster nodes and data sources. Passwords are never
printed.

The same parameters can also be written as CSV, one row per parameter, to
filter them in a spreadsheet or process them with scripts.

## Features

- Command `cmk-parameter-report` and web pages under *Setup › Maintenance ›
  Check Parameter Report* (for admins): create reports, follow the progress,
  cancel, download, delete.
- Host selection by Setup folder, host tag and host label.
- Base configuration plus profiles (e.g. one per customer) that only contain
  the differences; edited on the web page or as TOML files.
- CSV export alongside or instead of the PDF, in an Excel dialect
  (semicolon, BOM) or a plain one for scripts.
- Schedules per base/profile and mail with the report attached (sendmail, as
  for Checkmk notifications; the CSV as ZIP).
- Time-specific parameters with an appendix of the time periods used.
- PDF and mail texts in English or German, selectable date format; page
  size, columns, fonts and cover page texts are configurable.
- Fast: the Checkmk configuration is loaded only once and the pages are
  rendered in parallel. A run for 1,000 hosts takes about 30 seconds (in an
  emulated devcontainer) instead of about 40 minutes with `cmk -D` per host.

Tested with Checkmk 2.5.0p15 Ultimate; a preview package for Checkmk 3.0
is tested against its daily build. Needs only packages of the site's Python
(reportlab, pypdf).

## Important notes

- **Checkmk internals:** the project imports internal Checkmk modules that
  are not official APIs and can change with any Checkmk release. It
  therefore has to be adapted and tested before every Checkmk major release,
  and the package must match your Checkmk version: every release has one
  MKP per Checkmk version (`…-cmk2.5.mkp`, `…-cmk3.0.mkp`), and Checkmk
  refuses to enable the package of another version. After a Checkmk update
  to a new version, install the package for it.
- **Single sites only:** distributed monitoring is currently not supported.
  A report contains only the hosts of the site it runs on, not the hosts of
  remote sites.

## Installation

See [docs/installation.md](docs/installation.md).

## Usage

On the web page, or as the site user:

```bash
cmk-parameter-report                        # settings from ~/etc/parameter_report.toml
cmk-parameter-report --profile customer_a   # base + ~/etc/parameter_report.d/customer_a.toml
cmk-parameter-report --config ~/etc/parameter_report_linux.toml -v
```

All settings, the web pages, profiles, schedules and mail, status file, exit
codes, cron examples and measurements:
[docs/parameter_report.md](docs/parameter_report.md).

## Development

Tests run as the site user with the site's Python:

```bash
pytest                                   # unit tests; site tests are skipped without the test hosts
tests/fixtures/create_test_hosts.sh      # create 1,000 test hosts in the folder /spike
pytest -m site                           # integration tests against the site
black plugins tests && isort plugins tests && flake8 plugins tests
```

After a Checkmk update run the integration tests first (`pytest -m site`);
changes to the internals show up in `collector.py` and `gui/`.

The development environment is a devcontainer with a Checkmk site, based on
[checkmk-plugin-template](https://github.com/chexma/checkmk-plugin-template):

| Configuration | Checkmk | GUI on the host |
|---|---|---|
| `.devcontainer/devcontainer.json` | 2.5 (release target) | http://localhost:5001/cmk/ |
| `.devcontainer/cmk-3.0/devcontainer.json` | 3.0 daily build (experimental) | http://localhost:5003/cmk/ |

VS Code offers both on *Reopen in Container*. `.devcontainer/ci.sh` runs
lint, tests and validation; GitHub Actions runs it for both versions, a
failure on 3.0 does not fail the workflow.

One source, one MKP per Checkmk version. Code that differs between versions
lives in version adapters, `lib/collector_cmk25.py` / `collector_cmk30.py`
(loading the configuration) and `gui/compat_cmk25.py` / `compat_cmk30.py`
(GUI helpers); `collector.py` and `gui/compat.py` load the one of the
running version. `packaging/manifest.py` derives each version's manifest
from `package`: version `<version>+cmk<line>` (Checkmk sorts both the same),
its compatibility range, and only its adapters.
`tests/test_checkmk_imports.py` fails when a Checkmk version lacks a module
or function the plugin uses.

Building and releasing:

```bash
.devcontainer/build.sh        # MKP for the Checkmk version of this devcontainer,
                              # e.g. parameter_report-0.4.0-cmk2.5.mkp
git tag v0.4.0 && git push origin v0.4.0   # CI builds both MKPs, one release
```

The tag must match `version` in `package`, and `Changelog.md` needs a section
for it: the release text is taken from there. The 3.0 MKP is marked as a
preview while `.devcontainer/cmk-3.0/devcontainer.json` pins a daily or beta
build. On an Apple Silicon Mac the 3.0 MKP cannot be built locally (GNU tar
1.35 of the 3.0 image fails under emulation); take it from the workflow
artifact `mkp-cmk3.0`.

## License

GNU General Public License v3.0, see [LICENSE](LICENSE).
