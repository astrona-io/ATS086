#!/usr/bin/env bash
# A RequestAuthentication for probe accepts the issuer testing@starfleet.example
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
kubectl -n starfleet get requestauthentication -o json 2>/dev/null | jq -e '.items[] | select(any(.spec.jwtRules[]?; .issuer=="testing@starfleet.example"))' >/dev/null || fail "no RequestAuthentication with issuer testing@starfleet.example in starfleet"
pass "RequestAuthentication exists"
