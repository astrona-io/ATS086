#!/usr/bin/env bash
# shuttle cannot list pods in outpost or read secrets in starfleet
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
other="$(kubectl auth can-i list pods -n outpost --as=system:serviceaccount:starfleet:shuttle 2>/dev/null || true)"
secrets="$(kubectl auth can-i list secrets -n starfleet --as=system:serviceaccount:starfleet:shuttle 2>/dev/null || true)"
[ "$other" = "no" ] || fail "shuttle can list pods in outpost"
[ "$secrets" = "no" ] || fail "shuttle can list secrets in starfleet"
pass "shuttle is limited"
