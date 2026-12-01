#!/usr/bin/env bash
# Gateway bridge has an HTTPS listener that terminates TLS with bridge-tls
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
json="$(kubectl -n starfleet get gateway bridge -o json 2>/dev/null)" || fail "Gateway bridge not found in starfleet"
[ "$(echo "$json" | jq -r '.spec.gatewayClassName')" = "eg" ] || fail "gatewayClassName must be eg"
echo "$json" | jq -e '.spec.listeners[] | select(.protocol=="HTTPS" and .port==443 and .tls.mode=="Terminate" and (.tls.certificateRefs[0].name=="bridge-tls"))' >/dev/null || fail "no HTTPS listener on 443 with Terminate and certificateRefs bridge-tls"
pass "listener is configured"
