#!/usr/bin/env bash
# A request with the valid token gets HTTP 200
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
token="$(kubectl -n starfleet get configmap jwt-demo -o jsonpath='{.data.token}' 2>/dev/null)"
[ -n "$token" ] || fail "token not found in ConfigMap jwt-demo"
code="$(kubectl -n starfleet exec shuttle -- curl -s -m 8 -o /dev/null -w '%{http_code}' -H "Authorization: Bearer $token" http://probe.starfleet:9898/healthz 2>/dev/null || true)"
[ "$code" = "200" ] || fail "request with the valid token got HTTP '$code'"
pass "valid token is allowed"
