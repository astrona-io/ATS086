#!/usr/bin/env bash
# The policy default-deny-ingress still exists
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
kubectl -n starfleet get networkpolicy default-deny-ingress >/dev/null 2>&1 || fail "default-deny-ingress was deleted"
pass "default-deny-ingress exists"
