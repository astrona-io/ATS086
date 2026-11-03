#!/usr/bin/env bash
# A request with an invalid token gets HTTP 401
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
code="$(kubectl -n starfleet exec shuttle -- curl -s -m 8 -o /dev/null -w '%{http_code}' -H "Authorization: Bearer not-a-token" http://probe.starfleet:9898/healthz 2>/dev/null || true)"
[ "$code" = "401" ] || fail "request with an invalid token got HTTP '$code', expected 401"
pass "invalid token is rejected"
