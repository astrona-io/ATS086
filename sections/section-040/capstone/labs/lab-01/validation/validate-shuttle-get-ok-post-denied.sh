#!/usr/bin/env bash
# shuttle GET returns 200 and shuttle POST returns 403
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
code() { kubectl -n "$1" exec "$2" -c client -- curl -s -m 8 -o /dev/null -w '%{http_code}' ${4:+-X "$4" -d x} "$3" 2>/dev/null || true; }
g=""; p=""
for i in $(seq 1 10); do
  g="$(code starfleet shuttle http://probe.starfleet:9898/healthz)"
  p="$(code starfleet shuttle http://probe.starfleet:9898/healthz POST)"
  [ "$g" = "200" ] && [ "$p" = "403" ] && break
  sleep 3
done
[ "$g" = "200" ] || fail "shuttle GET got '$g'"
[ "$p" = "403" ] || fail "shuttle POST got '$p', expected 403"
pass "GET allowed and POST denied"
