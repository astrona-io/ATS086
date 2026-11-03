#!/usr/bin/env bash
# The Gateway has an HTTP listener on port 80 and keeps its HTTPS listener
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
json="$(kubectl -n starfleet get gateway bridge -o json 2>/dev/null)" || fail "Gateway bridge not found in starfleet"
echo "$json" | jq -e '.spec.listeners[] | select(.protocol=="HTTP" and .port==80)' >/dev/null || fail "no HTTP listener on port 80"
echo "$json" | jq -e '.spec.listeners[] | select(.protocol=="HTTPS" and .port==443 and .tls.mode=="Terminate")' >/dev/null || fail "the HTTPS listener on 443 is gone"
pass "HTTP and HTTPS listeners exist"
