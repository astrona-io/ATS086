#!/usr/bin/env bash
# shuttle receives HTTP 403 from /version
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
code="$(http_code starfleet shuttle http://probe.starfleet:9898/version)"
[ "$code" = "403" ] || fail "shuttle got HTTP '$code' from /version, expected 403"
pass "/version is denied with 403"
