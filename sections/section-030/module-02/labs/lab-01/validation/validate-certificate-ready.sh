#!/usr/bin/env bash
# cert-manager issued a ready Certificate for the Gateway
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
ok=""
for i in $(seq 1 30); do
  json="$(kubectl -n starfleet get certificates -o json 2>/dev/null)"
  if echo "$json" | jq -e '.items[] | select(.spec.secretName=="bridge-tls" and .spec.issuerRef.name=="starfleet-ca") | select([.status.conditions[]? | select(.type=="Ready" and .status=="True")] | length > 0)' >/dev/null 2>&1; then ok=1; break; fi
  sleep 3
done
[ -n "$ok" ] || fail "no ready Certificate for bridge-tls from starfleet-ca"
pass "Certificate is ready"
