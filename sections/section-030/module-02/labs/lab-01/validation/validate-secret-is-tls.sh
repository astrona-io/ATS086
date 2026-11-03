#!/usr/bin/env bash
# The Secret bridge-tls holds a certificate and a key
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
t="$(kubectl -n starfleet get secret bridge-tls -o jsonpath='{.type}' 2>/dev/null)"
[ "$t" = "kubernetes.io/tls" ] || fail "Secret bridge-tls has type '$t'"
c="$(kubectl -n starfleet get secret bridge-tls -o jsonpath='{.data.tls\.crt}' 2>/dev/null)"
[ -n "$c" ] || fail "Secret bridge-tls has no tls.crt"
pass "Secret is a TLS Secret"
