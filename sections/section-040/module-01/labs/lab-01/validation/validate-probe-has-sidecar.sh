#!/usr/bin/env bash
# The probe pod still runs with its sidecar
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
names="$(kubectl -n starfleet get pod -l app=probe -o jsonpath='{.items[0].spec.containers[*].name}' 2>/dev/null)"
echo "$names" | grep -q 'istio-proxy' || fail "probe has no istio-proxy container ($names)"
pass "probe has a sidecar"
