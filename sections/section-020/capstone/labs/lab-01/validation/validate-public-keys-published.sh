#!/usr/bin/env bash
# Every CiliumNode publishes a WireGuard public key
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
names="$(kubectl get ciliumnodes -o jsonpath='{.items[*].metadata.name}' 2>/dev/null)"
[ -n "$names" ] || fail "no CiliumNode objects found"
for n in $names; do
  key="$(kubectl get ciliumnode "$n" -o jsonpath='{.metadata.annotations.network\.cilium\.io/wg-pub-key}' 2>/dev/null)"
  [ -n "$key" ] || fail "CiliumNode $n has no wg-pub-key annotation"
done
pass "every node publishes a public key"
