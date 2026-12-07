#!/usr/bin/env bash
# Runs once after the container has been created (postCreateCommand).
set -Eeuo pipefail

OMD_ROOT="${OMD_ROOT:-/omd/sites/cmk}"
WORKSPACE="${WORKSPACE:-$(cd "$(dirname "$0")/.." && pwd)}"

# No symlinks from ~/local to workspace directories here: Checkmk 2.5 copies
# ~/local into a snapshot on every config generation and fails on symlinks to
# directories outside it (IsADirectoryError). Workspace directories the site
# needs are bind mounts in devcontainer.json; temp/ is not linked at all.

# The bind-mounted workspace belongs to the host user, not cmk: without this,
# git refuses to work in it ("detected dubious ownership").
git config --global --add safe.directory "$WORKSPACE"

# Fixed GUI login for local development only: cmkadmin / cmkadmin
set +u
source "$OMD_ROOT/.profile"
set -u
echo 'cmkadmin' | cmk-passwd -i cmkadmin

# Checkmk 3.0 (Ultimate/Pro) asks admins on every page how the site is
# licensed until someone chooses; a development site runs as trial. Nothing
# to do on versions without this selection.
python3 - <<'PY'
from datetime import datetime, timezone

try:
    from cmk.licensing.nonfree.trial_mode_selection import (
        TrialSelectionState,
        load_selection,
        save_selection,
    )
except ImportError:
    raise SystemExit(0)
import cmk.utils.paths

if load_selection(cmk.utils.paths.omd_root) is None:
    save_selection(
        cmk.utils.paths.omd_root,
        TrialSelectionState(selected_by="cmkadmin", selected_at=datetime.now(timezone.utc)),
    )
    print("licensing: trial mode selected")
PY
