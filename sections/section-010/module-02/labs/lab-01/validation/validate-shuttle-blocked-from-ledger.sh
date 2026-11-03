#!/usr/bin/env bash
# shuttle cannot reach the ledger Service
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
code="$(http_code starfleet shuttle http://ledger.starfleet:9898/healthz)"
[ "$code" != "200" ] || fail "shuttle reached the ledger Service"
pass "shuttle is blocked from ledger"
