#!/usr/bin/env bash
# An ALLOW policy allows only the shuttle identity with the GET method
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
json="$(kubectl -n starfleet get authorizationpolicy -o json 2>/dev/null)" || fail "cannot read AuthorizationPolicy"
echo "$json" | jq -e '.items[] | select((.spec.action // "ALLOW")=="ALLOW") | select([.spec.rules[]? | select(([.from[]?.source.principals[]? | select(.=="cluster.local/ns/starfleet/sa/shuttle" or .=="spiffe://cluster.local/ns/starfleet/sa/shuttle")] | length > 0) and ([.to[]?.operation.methods[]? | select(.=="GET")] | length > 0))] | length > 0)' >/dev/null || fail "no ALLOW rule combining the shuttle principal and GET"
echo "$json" | jq -e '[.items[] | select((.spec.action // "ALLOW")=="ALLOW") | .spec.rules[]? | .to[]?.operation.methods[]? | select(.!="GET")] | length == 0' >/dev/null || fail "only GET may be allowed"
pass "policy allows shuttle with GET"
