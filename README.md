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

Tested with Checkmk 2.5.0p15 Ultimate. Needs only packages of the site's
Python (reportlab, pypdf).

## Important notes

- **Checkmk internals:** the project imports internal Checkmk modules that
  are not official APIs and can change with any Checkmk release. It
  therefore has to be adapted and tested before every Checkmk major release,
  and the version of the extension must match your Checkmk version. The
  package is limited to Checkmk 2.5.x; Checkmk disables it on newer
  versions until a matching release is installed.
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
failure on 3.0 does not fail the workflow. The code runs on both versions;
the MKP (`package`) stays limited to 2.5 until it is tested against the
final 3.0. Version differences are confined to `lib/collector.py` (loading
the configuration) and `gui/compat.py` (moved GUI helpers);
`tests/test_checkmk_imports.py` fails when a Checkmk version lacks a module
or function the plugin uses.

## License

GNU General Public License v3.0, see [LICENSE](LICENSE).
