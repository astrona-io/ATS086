#!/usr/bin/env bash
# auditor in outpost reaches probe and drifter in outpost does not
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
a="$(http_code outpost auditor http://probe.starfleet:9898/healthz)"
d="$(http_code outpost drifter http://probe.starfleet:9898/healthz)"
[ "$a" = "200" ] || fail "auditor got HTTP '$a'"
[ "$d" != "200" ] || fail "drifter reached probe"
pass "auditor allowed and drifter blocked"
