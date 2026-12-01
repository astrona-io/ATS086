#!/usr/bin/env bash
# The shuttle pod lists pods with its mounted token and gets HTTP 200
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
code="$(kubectl -n starfleet exec shuttle -- sh -c 'curl -s -m 8 -o /dev/null -w "%{http_code}" --cacert /var/run/secrets/kubernetes.io/serviceaccount/ca.crt -H "Authorization: Bearer $(cat /var/run/secrets/kubernetes.io/serviceaccount/token)" https://kubernetes.default.svc/api/v1/namespaces/starfleet/pods' 2>/dev/null || true)"
[ "$code" = "200" ] || fail "the API server returned '$code' to shuttle"
pass "API server returns 200 to shuttle"
