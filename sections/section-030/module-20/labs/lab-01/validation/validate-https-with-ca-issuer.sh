#!/usr/bin/env bash
# shuttle reaches probe over HTTPS and the certificate comes from starfleet-ca
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
addr="$(kubectl -n envoy-gateway-system get svc -l gateway.envoyproxy.io/owning-gateway-name=bridge,gateway.envoyproxy.io/owning-gateway-namespace=starfleet -o jsonpath='{.items[0].spec.clusterIP}' 2>/dev/null)"
[ -n "$addr" ] || fail "proxy Service of Gateway bridge not found"
code="$(kubectl -n starfleet exec shuttle -- curl -sk -m 8 --resolve bridge.example.test:443:"$addr" -o /dev/null -w '%{http_code}' https://bridge.example.test/healthz 2>/dev/null || true)"
[ "$code" = "200" ] || fail "HTTPS request returned '$code'"
iss="$(kubectl -n starfleet exec shuttle -- curl -skv -m 8 --resolve bridge.example.test:443:"$addr" -o /dev/null https://bridge.example.test/healthz 2>&1 | grep -i 'issuer' || true)"
echo "$iss" | grep -q 'starfleet-ca' || fail "certificate issuer is not starfleet-ca: $iss"
pass "HTTPS works with a certificate from starfleet-ca"
