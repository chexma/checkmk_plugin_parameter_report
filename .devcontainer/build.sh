#!/usr/bin/env bash
# Build the MKP and copy it into the workspace. Run as the site user inside the
# devcontainer (or in CI).
#
# With packaging/manifest.py (one MKP per Checkmk version) it builds the
# package for the Checkmk version of this site: the manifest comes from
# "package" with version "<version>+cmk<line>", the compatibility range and
# only the version adapters of that line. The file in the workspace is named
# like the GitHub asset, e.g. parameter_report-0.4.0-cmk2.5.mkp.
# Without packaging/manifest.py it builds "package" as it is.
#
#   build.sh            package for the Checkmk version of this site
#   build.sh 2.5        the same, refusing to run on another version
#
# Only build on purpose: never use `mkp release` or `mkp disable` here, they
# delete the bind-mounted source files.
set -Eeuo pipefail

WORKSPACE="${WORKSPACE:-$(cd "$(dirname "$0")/.." && pwd)}"
BASE_MANIFEST="${WORKSPACE}/package"
OMD_ROOT="${OMD_ROOT:-/omd/sites/cmk}"
CMK_PACKAGES_PATH="${OMD_ROOT}/var/check_mk/packages"
SPLIT="${WORKSPACE}/packaging/manifest.py"

if [[ ! -f "$BASE_MANIFEST" ]]; then
    echo "ERROR: no MKP manifest at ${BASE_MANIFEST} (create one with 'mkp template <name>', see README)"
    exit 1
fi

MANIFEST="$BASE_MANIFEST"
if [[ -f "$SPLIT" ]]; then
    RUNNING=$(python3 -c 'import cmk.ccc.version as v; print(".".join(v.__version__.split(".")[:2]))')
    LINE="${1:-$RUNNING}"
    if [[ "$LINE" != "$RUNNING" ]]; then
        echo "ERROR: the package for Checkmk ${LINE} must be built on a Checkmk ${LINE} site (this is ${RUNNING})"
        exit 1
    fi
    MANIFEST="${OMD_ROOT}/tmp/check_mk/package.cmk${LINE}"
    mkdir -p "$(dirname "$MANIFEST")"
    python3 "$SPLIT" "$LINE" "$MANIFEST"
fi

read -r PKG_NAME VERSION < <(python3 -c '
import ast, sys
m = ast.literal_eval(open(sys.argv[1]).read())
print(m["name"], m["version"])
' "$MANIFEST")
ASSET="${PKG_NAME}-${VERSION/+/-}.mkp"  # as on GitHub: no "+" in the file name
echo "Building ${PKG_NAME} ${VERSION}..."

# mkp expects the manifest under var/check_mk/packages. The dev site registers
# the repo's "package" there (startup.sh); put it back after a split build.
ln -sfn "$MANIFEST" "${CMK_PACKAGES_PATH}/${PKG_NAME}"
trap 'ln -sfn "$BASE_MANIFEST" "${CMK_PACKAGES_PATH}/${PKG_NAME}"' EXIT

MKP_FILE="${OMD_ROOT}/var/check_mk/packages_local/${PKG_NAME}-${VERSION}.mkp"
rm -f "$MKP_FILE"
mkp package "${CMK_PACKAGES_PATH}/${PKG_NAME}"

if [[ ! -f "$MKP_FILE" ]]; then
    echo "ERROR: MKP file not found at ${MKP_FILE}"
    exit 1
fi
cp "$MKP_FILE" "${WORKSPACE}/${ASSET}"
echo "SUCCESS: ${ASSET}"

# GitHub Actions output (if running in CI)
if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
    {
        echo "pkgfile=${ASSET}"
        echo "pkgname=${PKG_NAME}"
        echo "pkgversion=${VERSION}"
    } >> "$GITHUB_OUTPUT"
fi
