#!/usr/bin/env bash
set -euo pipefail
BASE="$(cd "$(dirname "$0")/.." && pwd)"
PROPS="$BASE/jmeter/user.properties"

get() {
  grep -E "^$1=" "$PROPS" 2>/dev/null | tail -1 | cut -d= -f2- || echo "$2"
}

HOST=$(get host localhost)
PORT=$(get port 8080)
TOKEN=$(get token 518474929)
USER_ID=$(get user -1355218369)
CFG="${1:-1}"

URL="http://${HOST}:${PORT}/?token=${TOKEN}&user=${USER_ID}&config=${CFG}"
code=$(curl -s -o /dev/null -w "%{http_code}" --connect-timeout 3 "$URL" || echo "000")
echo "$URL → HTTP $code"
[[ "$code" == "200" ]] || exit 1
