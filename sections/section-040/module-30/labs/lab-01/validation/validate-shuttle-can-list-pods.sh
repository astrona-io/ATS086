#!/usr/bin/env bash
# The ServiceAccount shuttle can list pods in starfleet
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
answer="$(kubectl auth can-i list pods -n starfleet --as=system:serviceaccount:starfleet:shuttle 2>/dev/null || true)"
[ "$answer" = "yes" ] || fail "shuttle cannot list pods in starfleet (answer: '$answer')"
pass "shuttle can list pods in starfleet"
