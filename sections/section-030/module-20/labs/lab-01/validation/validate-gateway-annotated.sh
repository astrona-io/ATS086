#!/usr/bin/env bash
# Gateway bridge asks cert-manager for a certificate from starfleet-ca
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
json="$(kubectl -n starfleet get gateway bridge -o json 2>/dev/null)" || fail "Gateway bridge not found in starfleet"
[ "$(echo "$json" | jq -r '.metadata.annotations["cert-manager.io/cluster-issuer"]')" = "starfleet-ca" ] || fail "annotation cert-manager.io/cluster-issuer must be starfleet-ca"
echo "$json" | jq -e '.spec.listeners[] | select(.protocol=="HTTPS" and .hostname=="bridge.example.test" and .tls.mode=="Terminate" and .tls.certificateRefs[0].name=="bridge-tls")' >/dev/null || fail "no HTTPS listener for bridge.example.test with certificateRefs bridge-tls"
pass "Gateway is annotated"
