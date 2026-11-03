#!/usr/bin/env bash
# scout receives 403 and drifter cannot connect
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
code() { kubectl -n "$1" exec "$2" -c client -- curl -s -m 8 -o /dev/null -w '%{http_code}' ${4:+-X "$4" -d x} "$3" 2>/dev/null || true; }
s=""
for i in $(seq 1 10); do s="$(code starfleet scout http://probe.starfleet:9898/healthz)"; [ "$s" = "403" ] && break; sleep 3; done
[ "$s" = "403" ] || fail "scout got '$s', expected 403"
d="$(code outpost drifter http://probe.starfleet:9898/healthz)"
[ "$d" != "200" ] || fail "drifter reached probe in plain form"
pass "scout and drifter are refused"
