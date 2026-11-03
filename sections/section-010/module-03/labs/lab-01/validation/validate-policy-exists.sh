#!/usr/bin/env bash
# A CiliumNetworkPolicy named probe-l7 exists in starfleet
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
kubectl -n starfleet get ciliumnetworkpolicy probe-l7 >/dev/null 2>&1 || fail "CiliumNetworkPolicy probe-l7 not found in starfleet"
pass "policy probe-l7 exists"
