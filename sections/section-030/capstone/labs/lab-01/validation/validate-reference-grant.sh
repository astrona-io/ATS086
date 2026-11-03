#!/usr/bin/env bash
# A ReferenceGrant in vault lets Gateways from starfleet use Secrets
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
json="$(kubectl -n vault get referencegrants -o json 2>/dev/null)" || fail "cannot list ReferenceGrants in vault"
echo "$json" | jq -e '.items[] | select(([.spec.from[]? | select(.kind=="Gateway" and .namespace=="starfleet" and .group=="gateway.networking.k8s.io")] | length > 0) and ([.spec.to[]? | select(.kind=="Secret" and (.group=="" or .group==null))] | length > 0))' >/dev/null || fail "no ReferenceGrant in vault from Gateway in starfleet to Secret"
pass "ReferenceGrant is in place"
