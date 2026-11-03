#!/usr/bin/env bash
# A plain HTTP request gets status 301 and a Location on https
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
addr="$(kubectl -n envoy-gateway-system get svc -l gateway.envoyproxy.io/owning-gateway-name=bridge,gateway.envoyproxy.io/owning-gateway-namespace=starfleet -o jsonpath='{.items[0].spec.clusterIP}' 2>/dev/null)"
[ -n "$addr" ] || fail "proxy Service of Gateway bridge not found"
out="$(kubectl -n starfleet exec shuttle -- curl -s -m 8 --resolve bridge.example.test:80:"$addr" -o /dev/null -w '%{http_code} %{redirect_url}' http://bridge.example.test/healthz 2>/dev/null || true)"
case "$out" in
  "301 https://bridge.example.test"*) pass "HTTP request is redirected: $out" ;;
  *) fail "got '$out', expected 301 and a Location on https://bridge.example.test" ;;
esac
