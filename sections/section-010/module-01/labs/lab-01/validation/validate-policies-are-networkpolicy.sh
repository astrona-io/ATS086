#!/usr/bin/env bash
# No CiliumNetworkPolicy was used: the standard NetworkPolicy API enforces the rules
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
n="$(kubectl -n starfleet get ciliumnetworkpolicies.cilium.io -o name 2>/dev/null | wc -l | tr -d ' ')"
[ "$n" = "0" ] || fail "found $n CiliumNetworkPolicy objects; use NetworkPolicy"
m="$(kubectl -n starfleet get networkpolicy -o name | wc -l | tr -d ' ')"
[ "$m" -ge 2 ] || fail "expected at least two NetworkPolicy objects in starfleet"
pass "standard NetworkPolicy objects are used"
