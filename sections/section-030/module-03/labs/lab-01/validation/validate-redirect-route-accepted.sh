#!/usr/bin/env bash
# An HTTPRoute with a RequestRedirect filter is accepted on the http listener
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
json="$(kubectl -n starfleet get httproute -o json 2>/dev/null)" || fail "cannot list HTTPRoutes"
echo "$json" | jq -e '.items[] | select(any(.spec.rules[]?.filters[]?; .type=="RequestRedirect" and .requestRedirect.scheme=="https") and any(.spec.parentRefs[]?; .sectionName=="http") and any(.status.parents[]?.conditions[]?; .type=="Accepted" and .status=="True"))' >/dev/null || fail "no accepted redirect route bound to the http listener"
pass "redirect route is accepted"
