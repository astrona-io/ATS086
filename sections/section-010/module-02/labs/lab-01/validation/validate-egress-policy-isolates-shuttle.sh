#!/usr/bin/env bash
# A policy shuttle-egress isolates the egress of the shuttle pod
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
json="$(kubectl -n starfleet get networkpolicy shuttle-egress -o json 2>/dev/null)" || fail "NetworkPolicy shuttle-egress not found in starfleet"
[ "$(echo "$json" | jq -r '.spec.podSelector.matchLabels.app')" = "shuttle" ] || fail "the policy must select app=shuttle"
echo "$json" | jq -e '.spec.policyTypes | index("Egress")' >/dev/null || fail "policyTypes must include Egress"
pass "shuttle-egress isolates shuttle"
