#!/usr/bin/env bash
# A policy default-deny-all isolates ingress and egress of every pod in starfleet
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
json="$(kubectl -n starfleet get networkpolicy default-deny-all -o json 2>/dev/null)" || fail "NetworkPolicy default-deny-all not found in starfleet"
[ "$(echo "$json" | jq -c '.spec.podSelector')" = "{}" ] || fail "podSelector must be empty"
echo "$json" | jq -e '(.spec.policyTypes | index("Ingress")) != null and (.spec.policyTypes | index("Egress")) != null' >/dev/null || fail "policyTypes must list Ingress and Egress"
[ "$(echo "$json" | jq '(.spec.ingress // []) + (.spec.egress // []) | length')" = "0" ] || fail "the policy must have no rules"
pass "default-deny-all is in place"
