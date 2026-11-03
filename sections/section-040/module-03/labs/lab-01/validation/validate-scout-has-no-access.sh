#!/usr/bin/env bash
# The ServiceAccount scout cannot list pods
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
answer="$(kubectl auth can-i list pods -n starfleet --as=system:serviceaccount:starfleet:scout 2>/dev/null || true)"
[ "$answer" = "no" ] || fail "scout can list pods in starfleet (answer: '$answer')"
pass "scout has no access"
