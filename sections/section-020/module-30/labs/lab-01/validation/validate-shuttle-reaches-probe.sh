#!/usr/bin/env bash
# shuttle still receives HTTP 200 from probe
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
n1="$(kubectl -n starfleet get pod shuttle -o jsonpath='{.spec.nodeName}')"
n2="$(kubectl -n starfleet get pod -l app=probe -o jsonpath='{.items[0].spec.nodeName}')"
[ -n "$n1" ] && [ -n "$n2" ] && [ "$n1" != "$n2" ] || fail "shuttle and probe must run on different nodes"
code="$(http_code starfleet shuttle http://probe.starfleet:9898/healthz)"
[ "$code" = "200" ] || fail "shuttle got HTTP '$code' from probe"
pass "shuttle reaches probe"
