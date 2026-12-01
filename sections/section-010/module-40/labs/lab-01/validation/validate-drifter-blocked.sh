#!/usr/bin/env bash
# drifter cannot reach the probe Service
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
code="$(http_code outpost drifter http://probe.starfleet:9898/healthz)"
[ "$code" != "200" ] || fail "drifter reached the probe Service"
pass "drifter is blocked"
