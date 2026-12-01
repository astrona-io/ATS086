#!/usr/bin/env bash
# A policy default-deny-ingress isolates every pod in starfleet for ingress
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
json="$(kubectl -n starfleet get networkpolicy default-deny-ingress -o json 2>/dev/null)" || fail "NetworkPolicy default-deny-ingress not found in starfleet"
[ "$(echo "$json" | jq -c '.spec.podSelector')" = "{}" ] || fail "podSelector must be empty"
[ "$(echo "$json" | jq -c '.spec.policyTypes')" = '["Ingress"]' ] || fail "policyTypes must be [Ingress]"
[ "$(echo "$json" | jq '.spec.ingress // [] | length')" = "0" ] || fail "the policy must have no ingress rules"
pass "default-deny-ingress isolates every pod"
