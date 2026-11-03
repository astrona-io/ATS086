#!/usr/bin/env bash
# The Cilium ConfigMap enables node encryption
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
v="$(kubectl -n kube-system get configmap cilium-config -o jsonpath='{.data.encrypt-node}' 2>/dev/null)"
[ "$v" = "true" ] || fail "encrypt-node is '$v', expected 'true'"
pass "encrypt-node is true"
