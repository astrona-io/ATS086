#!/usr/bin/env bash
# starfleet requires STRICT mutual TLS
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
json="$(kubectl -n starfleet get peerauthentication -o json 2>/dev/null)" || fail "cannot read PeerAuthentication"
echo "$json" | jq -e '.items[] | select(.spec.mtls.mode=="STRICT" and (.spec.selector==null))' >/dev/null || fail "no namespace-wide STRICT PeerAuthentication"
pass "STRICT mTLS is set"
