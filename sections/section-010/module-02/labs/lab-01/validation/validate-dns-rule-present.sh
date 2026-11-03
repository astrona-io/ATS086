#!/usr/bin/env bash
# The policy allows port 53 towards the kube-dns pods
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
json="$(kubectl -n starfleet get networkpolicy shuttle-egress -o json 2>/dev/null)" || fail "NetworkPolicy shuttle-egress not found"
echo "$json" | jq -e '[.spec.egress[]? | select(any(.ports[]?; .port == 53))] | length > 0' >/dev/null || fail "no egress rule for port 53"
echo "$json" | jq -e '[.spec.egress[]? | select(any(.ports[]?; .port == 53 and .protocol == "UDP"))] | length > 0' >/dev/null || fail "no UDP 53 rule"
pass "DNS is allowed"
