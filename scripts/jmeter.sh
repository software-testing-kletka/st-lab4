#!/usr/bin/env bash
set -euo pipefail
BASE="$(cd "$(dirname "$0")/.." && pwd)"
HOME_DIR="${JMETER_HOME:-$BASE/.tools/apache-jmeter-5.6.3}"
BIN="$HOME_DIR/bin/jmeter"
[[ -x "$BIN" ]] || { echo "нет $BIN — распакуйте apache-jmeter-5.6.3 в .tools/" >&2; exit 1; }
cd "$BASE"
exec "$BIN" "$@"
