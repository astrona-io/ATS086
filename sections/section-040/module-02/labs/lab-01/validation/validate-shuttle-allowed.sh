#!/usr/bin/env bash
# shuttle receives HTTP 200 from probe
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
code() { kubectl -n "$1" exec "$2" -c client -- curl -s -m 8 -o /dev/null -w '%{http_code}' ${4:+-X "$4" -d x} "$3" 2>/dev/null || true; }
c=""
for i in $(seq 1 10); do c="$(code starfleet shuttle http://probe.starfleet:9898/healthz)"; [ "$c" = "200" ] && break; sleep 3; done
[ "$c" = "200" ] || fail "shuttle got HTTP '$c'"
pass "shuttle is allowed"
