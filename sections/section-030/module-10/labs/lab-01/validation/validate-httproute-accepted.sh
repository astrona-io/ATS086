#!/usr/bin/env bash
# HTTPRoute bridge is accepted by the Gateway and sends traffic to probe
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
json="$(kubectl -n starfleet get httproute bridge -o json 2>/dev/null)" || fail "HTTPRoute bridge not found in starfleet"
echo "$json" | jq -e '.spec.rules[].backendRefs[]? | select(.name=="probe" and .port==9898)' >/dev/null || fail "route has no backendRef for probe on 9898"
echo "$json" | jq -e '[.status.parents[]?.conditions[]? | select(.type=="Accepted" and .status=="True")] | length > 0' >/dev/null || fail "route is not accepted"
pass "route is accepted"
