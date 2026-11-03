#!/usr/bin/env bash
# An ALLOW policy on probe names the shuttle identity
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
json="$(kubectl -n starfleet get authorizationpolicy -o json 2>/dev/null)" || fail "cannot read AuthorizationPolicy in starfleet"
echo "$json" | jq -e '.items[] | select((.spec.action // "ALLOW")=="ALLOW") | select([.spec.rules[]?.from[]?.source.principals[]? | select(.=="cluster.local/ns/starfleet/sa/shuttle" or .=="spiffe://cluster.local/ns/starfleet/sa/shuttle")] | length > 0)' >/dev/null || fail "no ALLOW policy with the principal of shuttle"
echo "$json" | jq -e '[.items[] | select((.spec.action // "ALLOW")=="ALLOW") | .spec.rules[]?.from[]?.source.principals[]? | select(test("scout"))] | length == 0' >/dev/null || fail "the scout identity must not be allowed"
pass "ALLOW policy names shuttle only"
