#!/usr/bin/env bash
# allow-shuttle-to-probe allows app=shuttle on TCP 9898
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
selector="$(kubectl -n starfleet get networkpolicy allow-shuttle-to-probe -o jsonpath='{.spec.ingress[*].from[*].podSelector.matchLabels.app}' 2>/dev/null || true)"
port="$(kubectl -n starfleet get networkpolicy allow-shuttle-to-probe -o jsonpath='{.spec.ingress[*].ports[*].port}' 2>/dev/null || true)"
[ "$selector" = "shuttle" ] || fail "from selector is '$selector', expected shuttle"
[ "$port" = "9898" ] || fail "port is '$port', expected 9898"
pass "allow policy selects shuttle on 9898"
