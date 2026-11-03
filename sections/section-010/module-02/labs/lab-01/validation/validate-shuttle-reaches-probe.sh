#!/usr/bin/env bash
# shuttle receives HTTP 200 from the probe Service by name
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
code="$(http_code starfleet shuttle http://probe.starfleet:9898/healthz)"
[ "$code" = "200" ] || fail "shuttle got HTTP '$code' from the probe Service"
pass "shuttle reaches probe"
