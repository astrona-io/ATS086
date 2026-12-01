#!/usr/bin/env bash
# A request with no token gets HTTP 403
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
code="$(http_code starfleet shuttle http://probe.starfleet:9898/healthz)"
[ "$code" = "403" ] || fail "request without a token got HTTP '$code', expected 403"
pass "missing token is denied"
