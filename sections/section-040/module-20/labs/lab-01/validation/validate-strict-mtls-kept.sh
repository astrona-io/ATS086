#!/usr/bin/env bash
# Strict mutual TLS is still in place in starfleet
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
json="$(kubectl -n starfleet get peerauthentication -o json 2>/dev/null)" || fail "cannot read PeerAuthentication"
echo "$json" | jq -e '.items[] | select(.spec.mtls.mode=="STRICT")' >/dev/null || fail "no STRICT PeerAuthentication in starfleet"
pass "strict mTLS kept"
